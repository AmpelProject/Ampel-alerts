import pytest

from ampel.abstract.AbsAlertFilter import AbsAlertFilter
from ampel.dev.DevAmpelContext import DevAmpelContext
from ampel.protocol.AmpelAlertProtocol import AmpelAlertProtocol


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
