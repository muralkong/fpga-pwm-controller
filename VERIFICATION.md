# 실행 검증 기록

- 일자: 2026-10-26
- 환경: Linux x86_64, Python 3.12, Icarus Verilog 11.0
- Python: `python -m unittest discover -s tests -v` → **7개 통과**.
- 기본 데모: 50 MHz / 50 kHz / raw 50% / 100 ns, 4,000 샘플 생성.
- 참조 모델 결과: 중첩 0회, 정상 반복 구간 유효 high/low 듀티 각각 49.5%.
- RTL: `iverilog -g2012 -Wall -s tb_pwm_controller ...` 컴파일 성공.
- RTL 실행: `vvp ...` 성공.

```text
PASS: 954 observed clocks; duty zero/full, deadtime, invalid config, boundary update, async disable/reset.
```

이는 단위 논리 시험의 결과입니다. FPGA 보드 합성/배치배선/타이밍 분석과 실제 오실로스코프 검증은 아직 수행하지 않았습니다. Windows EXE 실행 검증과도 구분합니다.
