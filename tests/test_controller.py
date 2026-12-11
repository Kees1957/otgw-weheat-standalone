import unittest
from otgw_weheat.controller import StandaloneThermostat,validate_values

class FakeGateway:
    def __init__(self):
        self.ids=[];self.commands=[];self.lose_add=True;self.fail_ch=False
    async def command(self,cmd,value):
        self.commands.append((cmd,value))
        if cmd=="AA":
            self.ids.append(value)
            if self.lose_add:
                self.lose_add=False
                raise TimeoutError("ack lost after successful add")
        if cmd=="DA":
            if value not in self.ids:return "NF"
            self.ids.remove(value)
        if cmd=="CH" and self.fail_ch:raise ConnectionError("simulated failure")
        return value

class ControllerTests(unittest.IsolatedAsyncioTestCase):
    async def test_lost_add_ack_is_normalized_before_retry(self):
        gateway=FakeGateway();app=StandaloneThermostat(gateway)
        await app.configure()
        self.assertEqual(gateway.ids,["16","24"])

    async def test_cleanup_attempts_remaining_commands_after_failure(self):
        gateway=FakeGateway();gateway.fail_ch=True
        app=StandaloneThermostat(gateway);app.touched=True
        errors=await app.cleanup()
        self.assertTrue(errors)
        self.assertIn(("CS","0"),gateway.commands)
        self.assertIn(("RT","0"),gateway.commands)
        self.assertTrue(app.touched)

    async def test_timeout_is_not_treated_as_not_found(self):
        class BrokenGateway:
            async def command(self,*args):raise TimeoutError()
        app=StandaloneThermostat(BrokenGateway())
        with self.assertRaises(TimeoutError):await app.clear_owned_id("16")

    async def test_no_heating_uses_low_water_request(self):
        gateway=FakeGateway();app=StandaloneThermostat(gateway)
        await app.refresh(19,19,25,heating=False)
        self.assertIn(("CH","0"),gateway.commands)
        self.assertIn(("CS","10.00"),gateway.commands)
        self.assertFalse(any(cmd in ("SW","HW","RR") for cmd,_ in gateway.commands))

    async def test_only_owned_alternative_ids_are_touched(self):
        app=StandaloneThermostat(FakeGateway())
        with self.assertRaises(ValueError):await app.clear_owned_id("27")

    def test_invalid_temperature_rejected(self):
        for values in [(float("nan"),19,25),(19,99,25),(19,19,55)]:
            with self.assertRaises(ValueError):validate_values(*values)
