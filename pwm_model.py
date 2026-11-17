"""Integer-clock reference model of complementary PWM (steady enabled operation)."""
import math

def timing(clock_hz=50_000_000,pwm_hz=50_000,duty=.5,deadtime_ns=100):
    vals=(clock_hz,pwm_hz,duty,deadtime_ns)
    if not all(math.isfinite(x) for x in vals): raise ValueError('All timing values must be finite')
    if clock_hz<=0 or pwm_hz<=0: raise ValueError('Frequencies must be positive')
    if not 0<=duty<=1: raise ValueError('Duty must be in [0,1]')
    if deadtime_ns<0: raise ValueError('Deadtime must be nonnegative')
    period=round(clock_hz/pwm_hz)
    high=round(period*duty)
    dead=math.ceil(deadtime_ns*clock_hz/1e9-1e-12)
    if not 2<=period<=65535: raise ValueError('Requested PWM requires period outside 16-bit range [2,65535]')
    if not 0<=dead<period: raise ValueError('Deadtime must be less than one period')
    return {'clock_hz':clock_hz,'requested_pwm_hz':pwm_hz,'actual_pwm_hz':clock_hz/period,
            'requested_duty':duty,'raw_duty':high/period,'requested_deadtime_ns':deadtime_ns,
            'actual_deadtime_ns':dead*1e9/clock_hz,'period_ticks':period,'duty_ticks':high,'dead_ticks':dead}

class PWM:
    def __init__(self, period,duty,dead):
        self.configure(period,duty,dead)
        self.phase=0;self.target=False;self.blank=0;self.high=False;self.low=False
    def configure(self,period,duty,dead):
        if not all(isinstance(x,int) for x in (period,duty,dead)): raise ValueError('Integer ticks required')
        if not 2<=period<=65535 or not 0<=duty<=period or not 0<=dead<period: raise ValueError('Invalid timing')
        self.period=period;self.duty=duty;self.dead=dead
    def step(self,enable=True):
        if not enable:
            self.phase=0;self.target=False;self.blank=0;self.high=False;self.low=False
            return 0,0
        desired=self.phase<self.duty
        if desired!=self.target:
            self.target=desired
            if self.dead==0:self.high=desired;self.low=not desired;self.blank=0
            else:self.high=self.low=False;self.blank=self.dead-1
        elif self.blank:
            self.blank-=1;self.high=self.low=False
        else:self.high=self.target;self.low=not self.target
        self.phase=(self.phase+1)%self.period
        return int(self.high),int(self.low)

def simulate(config,cycles=4):
    if not isinstance(cycles,int) or cycles<2 or cycles>100:raise ValueError('cycles must be an integer from 2 to 100')
    n=config['period_ticks']*cycles
    if n>1_000_000:raise ValueError('Demo limited to 1,000,000 clock samples; reduce cycles')
    m=PWM(config['period_ticks'],config['duty_ticks'],config['dead_ticks']); rows=[]
    for i in range(n):
        hi,lo=m.step()
        rows.append({'tick':i,'time_s':i/config['clock_hz'],'phase':i%config['period_ticks'],'high':hi,'low':lo})
    steady=rows[config['period_ticks']:]
    summary={**config,'cycles':cycles,'samples':len(rows),'overlap_samples':sum(r['high'] and r['low'] for r in rows),
             'effective_high_duty':sum(r['high'] for r in steady)/len(steady),'effective_low_duty':sum(r['low'] for r in steady)/len(steady),
             'scope':'Python steady-enabled reference model; RTL reset/config synchronization verified by separate HDL testbench.'}
    return rows,summary
