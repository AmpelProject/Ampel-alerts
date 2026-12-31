import sys
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from pytest_mock import MockerFixture

from ampel.alert.AlertConsumer import AlertConsumer
from ampel.alert.AmpelAlert import AmpelAlert
from ampel.cli.main import main
from ampel.dev.DevAmpelContext import DevAmpelContext
from ampel.log.AmpelLogger import AmpelLogger
from ampel.model.UnitModel import UnitModel
from ampel.template.EasyAlertConsumerTemplate import EasyAlertConsumerTemplate

if TYPE_CHECKING:
    pass


@pytest.mark.parametrize("muxer", [None, "DummyMuxer"])
@pytest.mark.usefixtures("_dummy_units")
def test_instantiation(dev_context: DevAmpelContext, muxer):
    tpl = EasyAlertConsumerTemplate(
        **{
            "channel": "TEST_CHANNEL",
            "supplier": {
                "unit": "UnitTestAlertSupplier",
                "config": {
                    "alerts": [
                        AmpelAlert(
                            id=0,
                            stock="stockystock",
                            datapoints=[{"id": 0, "body": {"thing": 1}}],
                        )
                    ]
                },
            },
            "shaper": "NoShaper",
            "compiler_opts": {},
            "combiner": "T1SimpleCombiner",
            "filter": "DummyFilter",
            "muxer": muxer,
            "t2_compute": [
                {"unit": "DummyStockT2Unit"},
                {"unit": "DummyPointT2Unit"},
                {"unit": "DummyStateT2Unit"},
                {
                    "unit": "DummyTiedStateT2Unit",
                    "config": {"t2_dependency": [{"unit": "DummyStockT2Unit"}]},
                },
            ],
        }
    )

    model = UnitModel(**tpl.morph(dev_context.config.get(), AmpelLogger.get_logger()))

    Klass = dev_context.loader.get_class_by_name(model.unit, AlertConsumer)
    consumer = Klass.new(
        context=dev_context, process_name="foo", **model.config | {"raise_exc": True}
    )

    # consumer = dev_context.new_context_unit(
    #     model.unit, process_name="foo", **model.config | {"raise_exc": True}
    # )
    assert consumer.run() == 1

    # extra points inserted by muxer
    extra = 5 if muxer else 0
    for tier, count in [(0, 1 + extra), (1, 1), (2, 4 + extra)]:
        assert (
            dev_context.db.get_collection(f"t{tier}").estimated_document_count()
            == count
        )


@contextmanager
def argv_context(args: list[str]):
    argv = sys.argv
    try:
        sys.argv = args
        yield
    finally:
        sys.argv = argv


def run(args: list[str]) -> int | str | None:
    try:
        with argv_context(args):
            main()
        return None
    except SystemExit as se:
        return se.code


@pytest.mark.usefixtures("_dummy_units")
def test_job_file(
    test_config_path, dev_context: DevAmpelContext, mocker: MockerFixture
):
    mock = mocker.patch.object(
        AlertConsumer, "proceed", side_effect=AlertConsumer.proceed, autospec=True
    )
    assert (
        run(
            [
                "ampel",
                "job",
                "--config",
                str(test_config_path),
                "--no-conf-check",
                "--schema",
                str(Path(__file__).parent / "template_job.yaml"),
            ]
        )
        is None
    )
    assert mock.called
