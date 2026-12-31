import pytest
import yaml

from ampel.abstract.AbsAlertFilter import AbsAlertFilter
from ampel.dev.DevAmpelContext import DevAmpelContext
from ampel.log.AmpelLogger import AmpelLogger
from ampel.protocol.AmpelAlertProtocol import AmpelAlertProtocol


@pytest.fixture(autouse=True)
def _clear_ampel_logger_cache():
    AmpelLogger.loggers.clear()
    yield
    AmpelLogger.loggers.clear()


@pytest.fixture
def test_config_path(tmp_path, testing_config):
    """Extend pytest-ampel-core's generated config with this project's test channel."""
    with open(testing_config) as f:
        config = yaml.safe_load(f)

    config.setdefault("channel", {})["TEST_CHANNEL"] = {
        "channel": "TEST_CHANNEL",
        "version": 0,
        "active": True,
        "hash": None,
        "distrib": None,
        "source": None,
        "contact": None,
        "access": [],
        "members": None,
        "policy": [],
    }

    config_path = tmp_path / "testing-config.yaml"
    config_path.write_text(yaml.safe_dump(config))
    return config_path


@pytest.fixture
def dev_context(test_config_path, _mongomock, ampel_vault):
    """Load the generated test config with the plugin's mocked Mongo backend."""
    return DevAmpelContext.load(
        test_config_path,
        vault=ampel_vault,
        purge_db=True,
    )


class DummyFilter(AbsAlertFilter):
    def process(self, alert: AmpelAlertProtocol) -> bool | int | None:
        return True


@pytest.fixture
def _dummy_units(dev_context: DevAmpelContext):
    # Register dummy units in-process so gen_config_id can find them.
    from ampel.test import dummy  # noqa: PLC0415

    for name, klass in dummy.__dict__.items():
        if name.startswith("Dummy"):
            dev_context.register_unit(klass)
    dev_context.register_unit(DummyFilter)
