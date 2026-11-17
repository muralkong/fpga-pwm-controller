# FPGA PWM 제어 모듈

<!-- generated-demo-preview -->
![실행 결과 미리보기](docs/preview.svg)

**실행 결과:** [예제 보고서](examples/demo/report.html) · **실행/EXE 빌드:** [BUILDING.md](BUILDING.md)

보고서는 저장소를 내려받은 뒤 브라우저로 열면 됩니다. 그림은 포함된 합성 데이터 또는 설계 예제의 실제 계산 결과입니다.
<!-- end-generated-demo-preview -->

정수 클록 기반 상보 PWM, 비동기 출력 차단, 복귀 동기화, 주기 경계 설정 변경을 구현한 Verilog 프로젝트입니다. Python 프로그램으로 타이밍을 계산하고 파형을 볼 수 있으며, 별도의 **실제 HDL 시뮬레이션 테스트벤치**로 RTL을 검증합니다.

## 실행

Python 3.10 이상, 외부 패키지 불필요.

```bash
python app.py --demo --output output
python app.py --clock-hz 50000000 --pwm-hz 25000 --duty 0.3 --deadtime-ns 150 --cycles 4 --output custom_output
python -m unittest discover -s tests -v
```

`report.html`, `waveform.csv`, `results.json`, `parameters.vh`가 생성됩니다. 프로그램은 FPGA 보드나 전력회로를 구동하지 않습니다.

## 기본 설계값과 계산

| 항목 | 값 |
|---|---:|
| FPGA 클록 | 50 MHz |
| PWM 요청/실제 주파수 | 50 kHz |
| 한 주기 | 1,000 클록 |
| raw duty | 500 / 1,000 = 50% |
| 요청/실제 데드타임 | 100 ns = 5 클록 |
| 정상 반복 구간의 high/low 유효 듀티 | 각각 49.5% |
| 듀티 카운트 1단계 | 0.1% |

`Period = round(clock_hz / pwm_hz)`, `DutyTicks = round(Period × duty)`, `DeadTicks = ceil(deadtime_ns × clock_hz / 1e9)`로 계산합니다. 요청 주파수와 실제 주파수를 별도로 출력합니다. 16비트 카운터 범위는 2~65,535입니다. 카운터 폭이 16비트라고 모든 주파수에서 듀티 해상도가 16비트가 되는 것은 아닙니다.

전환 시 현재 게이트를 끄고 정확히 `DeadTicks` 클록 구간 동안 양쪽을 끈 후 반대 게이트를 켭니다. 지정된 펄스가 데드타임보다 짧으면 해당 출력 펄스는 사라질 수 있으며, 0%/100%는 정상 구간에서 각각 low/high 한쪽만 계속 켜집니다.

## RTL 인터페이스

- `reset_n=0` 또는 `enable=0`: 두 출력을 비동기로 OFF. 설정과 위상은 기본값으로 초기화됩니다.
- 활성 복귀: `enable & reset_n`을 2개 플립플롭으로 동기화한 뒤 운전합니다.
- `cfg_valid`: 현재 클록 도메인에서 한 클록 이상 assert하여 period/duty/dead 값을 버퍼에 기록합니다.
- 버퍼 값은 `phase == 0`인 주기 경계에서 적용됩니다. 적용 전에 여러 번 쓰면 마지막 값이 남습니다. 경계에서 새 값이 동시에 들어오면 다음 경계까지 버퍼에 보존합니다.
- `configuration_ok`: 적용된 설정의 유효성을 표시합니다. enable 상태 표시가 아닙니다.
- 잘못된 period/duty/dead 조합이 적용되면 양쪽을 OFF하고 후속 정상 설정을 기다립니다.

설정 입력은 `clk`에 동기라는 전제입니다. 다른 클록 도메인/외부 버튼에서 직접 연결하는 CDC 처리, 핀 배치, 기종별 타이밍 제약, 게이트 드라이버 및 전력단은 후속 보드 설계 범위입니다. 본 저장소는 합성 가능한 RTL과 논리 검증을 제공하며 특정 FPGA의 place-and-route/timing closure 또는 전력단 실측을 완료했다고 주장하지 않습니다.

## HDL 검증

Icarus Verilog가 설치된 환경에서:

```bash
mkdir -p output
iverilog -g2012 -Wall -s tb_pwm_controller -o output/pwm_tb rtl/pwm_controller.v tb/tb_pwm_controller.v
vvp output/pwm_tb
```

성공 시 `PASS: ... observed clocks...`를 출력하며 `pwm_waveform.vcd`가 현재 폴더에 생성됩니다. 테스트벤치는 중첩이나 잘못된 출력에서 `$fatal`로 종료합니다. 검증한 항목은 duty 0/100%, 데드타임 0/2/3/4클록, 짧은 펄스 억제, invalid 설정의 OFF, 주기 중 설정 변경 억제, 비동기 disable/reset, 동기 복귀입니다.

Python 모델은 **steady enabled 구간의 수치 모델**입니다. RTL의 reset/enable 동기화와 설정 버퍼 동작은 Verilog 테스트벤치에서 검증합니다. 실제 실행 기록은 [VERIFICATION.md](VERIFICATION.md)를 확인하십시오.

## 구조

| 경로 | 역할 |
|---|---|
| `rtl/pwm_controller.v` | 상보 PWM RTL |
| `tb/tb_pwm_controller.v` | 자기검증 HDL 테스트벤치 |
| `pwm_model.py` | 타이밍 계산 및 참조 모델 |
| `app.py` | 보고서/CSV 생성 CLI |
| `tests/test_pwm.py` | 입력 검증과 정수 조합 검증 |
| `sample_data/default_timing.json` | 기본 설정 명세 |

## 자동 검증과 Windows 실행 파일

`main`에 push하면 [Linux 시험·데모](https://github.com/muralkong/fpga-pwm-controller/actions/workflows/test.yml)와 [Windows EXE 빌드](https://github.com/muralkong/fpga-pwm-controller/actions/workflows/windows-exe.yml)가 실행됩니다. Windows 워크플로는 단위시험 → EXE 빌드 → EXE 명령줄 데모 실행을 거칩니다. 실제 성공 여부는 해당 Actions 실행 결과에서 확인합니다.

성공한 Windows 실행의 **Artifacts**에서 `fpga-pwm-controller-windows` ZIP을 내려받아 전체를 압축 해제하고 `dist/run_demo_windows.bat`을 실행합니다. 결과물 보관 기간은 14일이며, 소스 실행과 직접 재빌드 방법은 [BUILDING.md](BUILDING.md)에 있습니다.
