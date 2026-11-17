"""Calculate and simulate FPGA PWM timing. Actual RTL is included in rtl/."""
import argparse,csv,json
from pathlib import Path
from pwm_model import timing,simulate
from reporting import report,chart,table

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--demo',action='store_true',help='Use default 50 MHz / 50 kHz / 50%% / 100 ns timing')
    p.add_argument('--clock-hz',type=float,default=50_000_000)
    p.add_argument('--pwm-hz',type=float,default=50_000)
    p.add_argument('--duty',type=float,default=.5)
    p.add_argument('--deadtime-ns',type=float,default=100)
    p.add_argument('--cycles',type=int,default=4)
    p.add_argument('--output',type=Path,default=Path('output'))
    a=p.parse_args()
    try:cfg=timing(a.clock_hz,a.pwm_hz,a.duty,a.deadtime_ns);rows,summary=simulate(cfg,a.cycles)
    except ValueError as e:p.error(str(e))
    a.output.mkdir(parents=True,exist_ok=True)
    with (a.output/'waveform.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (a.output/'results.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    (a.output/'parameters.vh').write_text('// Generated timing values. Instantiate pwm_controller with these values.\n'+f'localparam PERIOD_TICKS = {cfg["period_ticks"]};\nlocalparam DUTY_TICKS = {cfg["duty_ticks"]};\nlocalparam DEAD_TICKS = {cfg["dead_ticks"]};\n',encoding='utf-8')
    shown=rows[:min(2*cfg['period_ticks'],100_000)]
    # Compact digital waveform: retain every transition and both sides of the step.
    x=[];ys={'high gate':[],'low gate':[]};prev=None
    for r in shown:
        pair=(r['high'],r['low'])
        if pair!=prev or r is shown[-1]:
            if prev is not None:x.append(r['time_s']);ys['high gate'].append(prev[0]);ys['low gate'].append(prev[1])
            x.append(r['time_s']);ys['high gate'].append(pair[0]);ys['low gate'].append(pair[1]);prev=pair
    content='<section><h2>정수 클록 기반 설계</h2><p>Period = round(fclock / fPWM), DutyTicks = round(Period × duty), DeadTicks = ceil(deadtime × fclock).</p><p>시뮬레이션은 활성 운전 구간을 표시합니다. RTL은 비동기 출력 차단, 2단계 동기 복귀, 주기 경계에서의 설정 적용을 추가 구현합니다.</p><div class="note">Python 그래프와 실제 HDL 시뮬레이션은 별도 검증입니다. HDL 시험 결과는 VERIFICATION.md와 self-checking 테스트벤치를 참조하십시오. 전력 회로 실측 결과는 포함하지 않습니다.</div></section>'
    content+=chart(ys,x,'상보 PWM 파형 / 최초 2주기','logic level')
    content+='<section><h2>계산 결과</h2>'+table(['항목','값'],[(k,v) for k,v in summary.items() if k!='scope'])+'</section>'
    report(a.output/'report.html','FPGA PWM 제어 모듈','정수 클록 시뮬레이션 · 합성 가능한 Verilog · 데드타임과 설정 경계 검증',{'양자화 후 PWM':f'{cfg["actual_pwm_hz"]:,.1f} Hz','주기 카운트':cfg['period_ticks'],'설정된 데드타임':f'{cfg["actual_deadtime_ns"]:.1f} ns','상보 중첩':summary['overlap_samples']},content)
    print(f'Report: {(a.output/"report.html").resolve()}')
    print(f'Period={cfg["period_ticks"]}, high={cfg["duty_ticks"]}, dead={cfg["dead_ticks"]}; overlap={summary["overlap_samples"]}')
if __name__=='__main__':main()
