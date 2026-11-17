`timescale 1ns/1ps
module tb_pwm_controller;
    reg clk=0, reset_n=0, enable=0, cfg_valid=0;
    reg [15:0] cfg_period=20, cfg_duty=8, cfg_dead=2;
    wire pwm_high, pwm_low, configuration_ok;
    integer hi_count, lo_count, off_count, checks=0;
    pwm_controller #(.DEFAULT_PERIOD(20), .DEFAULT_DUTY(8), .DEFAULT_DEAD(2)) dut(
        .clk(clk), .reset_n(reset_n), .enable(enable), .cfg_valid(cfg_valid),
        .cfg_period(cfg_period), .cfg_duty(cfg_duty), .cfg_dead(cfg_dead),
        .pwm_high(pwm_high), .pwm_low(pwm_low), .configuration_ok(configuration_ok));
    always #5 clk=~clk;
    always @(posedge clk) begin
        #1;
        if ((pwm_high !== 0 && pwm_high !== 1) || (pwm_low !== 0 && pwm_low !== 1)) $fatal(1,"Unknown output");
        if (pwm_high && pwm_low) $fatal(1,"Complementary overlap");
        if ((!enable || !reset_n) && (pwm_high || pwm_low)) $fatal(1,"Output during disable/reset");
        checks=checks+1;
    end
    task configure;
        input [15:0] p,d,dead;
        begin
            @(negedge clk);cfg_period=p;cfg_duty=d;cfg_dead=dead;cfg_valid=1;
            @(negedge clk);cfg_valid=0;
            repeat(70) @(negedge clk);
        end
    endtask
    task check_counts;
        input integer n,expected_hi,expected_lo;
        begin
            hi_count=0;lo_count=0;off_count=0;
            repeat(n) begin
                @(posedge clk);#2;
                if(pwm_high)hi_count=hi_count+1;
                if(pwm_low)lo_count=lo_count+1;
                if(!pwm_high&&!pwm_low)off_count=off_count+1;
            end
            if(hi_count!=expected_hi || lo_count!=expected_lo)
                $fatal(1,"Counts hi=%0d lo=%0d; expected hi=%0d lo=%0d",hi_count,lo_count,expected_hi,expected_lo);
        end
    endtask
    initial begin
        $dumpfile("pwm_waveform.vcd");$dumpvars(0,tb_pwm_controller);
        #22; reset_n=1;enable=1;
        repeat(80)@(negedge clk);
        check_counts(20,6,10); // 8-2 high, 12-2 low, four dead clocks
        configure(20,0,2);check_counts(20,0,20);
        configure(20,20,2);check_counts(20,20,0);
        configure(20,8,0);check_counts(20,8,12);
        configure(20,1,4);check_counts(20,0,15); // too-short pulse suppressed
        configure(20,8,3);check_counts(20,5,9);
        configure(0,8,3);check_counts(20,0,0);
        if(configuration_ok!==0)$fatal(1,"Invalid configuration accepted");
        configure(20,8,2);check_counts(20,6,10);
        if(configuration_ok!==1)$fatal(1,"Valid configuration rejected");
        // Apply a config in the middle of a period; active word changes only at boundary.
        wait(dut.phase==8);@(negedge clk);cfg_period=20;cfg_duty=6;cfg_dead=2;cfg_valid=1;
        @(negedge clk);cfg_valid=0;
        if(dut.duty_active!==8)$fatal(1,"Mid-cycle configuration change");
        repeat(70)@(negedge clk);check_counts(20,4,12);
        // An asynchronous disable must clear both outputs before the next clock.
        wait(pwm_high==1);#2;enable=0;#1;
        if(pwm_high!==0||pwm_low!==0)$fatal(1,"Async disable failed");
        #2;enable=1;
        @(posedge clk);#2;if(pwm_high||pwm_low)$fatal(1,"Release before synchronization");
        @(posedge clk);#2;if(pwm_high||pwm_low)$fatal(1,"Release before second synchronization clock");
        repeat(80)@(negedge clk);check_counts(20,6,10); // disable resets defaults
        #2;reset_n=0;#1;if(pwm_high||pwm_low)$fatal(1,"Async reset failed");
        $display("PASS: %0d observed clocks; duty zero/full, deadtime, invalid config, boundary update, async disable/reset.",checks);
        $finish;
    end
    initial begin #100000; $fatal(1,"Timeout");end
endmodule
