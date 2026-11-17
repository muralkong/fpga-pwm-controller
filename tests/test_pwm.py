import unittest
from pwm_model import timing,simulate,PWM
class PWMTests(unittest.TestCase):
    def test_default_timing_and_effective_duty(self):
        cfg=timing();self.assertEqual((cfg['period_ticks'],cfg['duty_ticks'],cfg['dead_ticks']),(1000,500,5))
        rows,s=simulate(cfg);self.assertEqual(s['overlap_samples'],0)
        self.assertAlmostEqual(s['effective_high_duty'],.495);self.assertAlmostEqual(s['effective_low_duty'],.495)
    def test_every_integer_duty_and_deadtime_no_overlap(self):
        for period in (2,5,20):
            for duty in range(period+1):
                for dead in range(period):
                    m=PWM(period,duty,dead)
                    for _ in range(period*3):
                        h,l=m.step();self.assertFalse(h and l)
    def test_zero_and_full_duty(self):
        for duty,expected in [(0,(0,1)),(20,(1,0))]:
            m=PWM(20,duty,3)
            for _ in range(30):pair=m.step()
            self.assertEqual(pair,expected)
    def test_exact_deadtime_and_short_pulse_suppression(self):
        m=PWM(20,8,2);rows=[m.step() for _ in range(40)][20:]
        self.assertEqual(sum(h for h,l in rows),6);self.assertEqual(sum(l for h,l in rows),10)
        m=PWM(20,1,4);rows=[m.step() for _ in range(40)][20:]
        self.assertEqual(sum(h for h,l in rows),0);self.assertEqual(sum(l for h,l in rows),15)
    def test_disable_is_off_and_restart(self):
        m=PWM(20,8,2)
        for _ in range(5):m.step()
        self.assertEqual(m.step(False),(0,0));self.assertEqual(m.phase,0)
        self.assertEqual(m.step(),(0,0));self.assertEqual(m.step(),(0,0));self.assertEqual(m.step(),(1,0))
    def test_deadtime_is_rounded_up(self):
        cfg=timing(deadtime_ns=101);self.assertEqual(cfg['dead_ticks'],6);self.assertEqual(cfg['actual_deadtime_ns'],120)
    def test_invalid_timing(self):
        for kw in [{'pwm_hz':0},{'duty':1.1},{'deadtime_ns':-1},{'clock_hz':float('nan')},{'pwm_hz':1},{'deadtime_ns':20_000}]:
            with self.assertRaises(ValueError):timing(**kw)
if __name__=='__main__':unittest.main()
