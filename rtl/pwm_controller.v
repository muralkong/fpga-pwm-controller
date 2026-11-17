`timescale 1ns/1ps
// Configurable complementary PWM. Asynchronous OFF, synchronized release.
// Configuration is buffered and applied only at phase == 0.
module pwm_controller #(
    parameter WIDTH = 16,
    parameter DEFAULT_PERIOD = 1000,
    parameter DEFAULT_DUTY = 500,
    parameter DEFAULT_DEAD = 5
)(
    input wire clk,
    input wire reset_n,
    input wire enable,
    input wire cfg_valid,
    input wire [WIDTH-1:0] cfg_period,
    input wire [WIDTH-1:0] cfg_duty,
    input wire [WIDTH-1:0] cfg_dead,
    output reg pwm_high,
    output reg pwm_low,
    output wire configuration_ok
);
    wire async_ok = reset_n & enable;
    (* ASYNC_REG = "TRUE" *) reg [1:0] release_sync;
    reg [WIDTH-1:0] phase;
    reg [WIDTH-1:0] period_active, duty_active, dead_active;
    reg [WIDTH-1:0] pending_period, pending_duty, pending_dead;
    reg pending_valid, active_valid;
    reg target_high;
    reg [WIDTH-1:0] blank_remaining;
    wire boundary_load = (phase == 0) && pending_valid;
    wire pending_ok = (pending_period >= 2) && (pending_duty <= pending_period) && (pending_dead < pending_period);
    wire [WIDTH-1:0] period_effective = boundary_load ? ((pending_period >= 2) ? pending_period : 2) : period_active;
    wire [WIDTH-1:0] duty_effective = boundary_load ? pending_duty : duty_active;
    wire [WIDTH-1:0] dead_effective = boundary_load ? pending_dead : dead_active;
    wire valid_effective = boundary_load ? pending_ok : active_valid;
    wire desired_high = phase < duty_effective;
    assign configuration_ok = active_valid;

    always @(posedge clk or negedge async_ok) begin
        if (!async_ok) release_sync <= 2'b00;
        else release_sync <= {release_sync[0], 1'b1};
    end

    always @(posedge clk or negedge async_ok) begin
        if (!async_ok) begin
            phase <= 0;
            period_active <= (DEFAULT_PERIOD >= 2) ? DEFAULT_PERIOD : 2;
            duty_active <= DEFAULT_DUTY;
            dead_active <= DEFAULT_DEAD;
            active_valid <= (DEFAULT_PERIOD >= 2) && (DEFAULT_DUTY <= DEFAULT_PERIOD) && (DEFAULT_DEAD < DEFAULT_PERIOD);
            pending_period <= 0; pending_duty <= 0; pending_dead <= 0;
            pending_valid <= 0; target_high <= 0; blank_remaining <= 0;
            pwm_high <= 0; pwm_low <= 0;
        end else begin
            if (cfg_valid) begin
                pending_period <= cfg_period;
                pending_duty <= cfg_duty;
                pending_dead <= cfg_dead;
                pending_valid <= 1;
            end
            if (!release_sync[1]) begin
                phase <= 0; target_high <= 0; blank_remaining <= 0;
                pwm_high <= 0; pwm_low <= 0;
            end else begin
                if (boundary_load) begin
                    period_active <= period_effective;
                    duty_active <= duty_effective;
                    dead_active <= dead_effective;
                    active_valid <= pending_ok;
                    // If a new word arrives now, preserve it for the next boundary.
                    pending_valid <= cfg_valid;
                end
                if (phase >= period_effective - 1'b1) phase <= 0;
                else phase <= phase + 1'b1;
                if (!valid_effective) begin
                    pwm_high <= 0; pwm_low <= 0;
                    blank_remaining <= 0; target_high <= desired_high;
                end else if (desired_high != target_high) begin
                    target_high <= desired_high;
                    if (dead_effective == 0) begin
                        pwm_high <= desired_high; pwm_low <= !desired_high;
                        blank_remaining <= 0;
                    end else begin
                        pwm_high <= 0; pwm_low <= 0;
                        blank_remaining <= dead_effective - 1'b1;
                    end
                end else if (blank_remaining != 0) begin
                    blank_remaining <= blank_remaining - 1'b1;
                    pwm_high <= 0; pwm_low <= 0;
                end else begin
                    pwm_high <= target_high; pwm_low <= !target_high;
                end
            end
        end
    end
endmodule
