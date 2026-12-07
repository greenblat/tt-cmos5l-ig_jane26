`timescale 1ns / 1ps
module ram_subsystem (
    input clk, input rst_n,
    input drct_access, input drct_wr, input [15:0] drct_addr,
    input [31:0] drct_wdata, output [31:0] drct_rdata, output drct_ready,
    input cpu_rd, input [15:0] cpu_addr,
    output [7:0] cpu_rdata, output cpu_ready
);
    // The CPU issues one request at a time. Retain it if a direct access
    // owns the single RAM port on the request cycle.
    reg deferred_valid;
    reg [15:0] deferred_addr;
    wire issue_cpu = !drct_access && (deferred_valid || cpu_rd);
    wire [15:0] issue_addr = deferred_valid ? deferred_addr : cpu_addr;
    wire [15:0] ram_addr = drct_access ? drct_addr : issue_addr;
    wire ram_enable = drct_access || issue_cpu;
    wire [127:0] wideq;

    ram_module ramx (
        .CLK(clk), .D(drct_wdata), .QQ(drct_rdata), .A(ram_addr),
        .WEN(!(drct_access && drct_wr)), .CEN(!ram_enable),
        .VLD(), .WIDEQ(wideq)
    );

    reg cpu_valid0, cpu_valid1;
    reg [3:0] offset0, offset1;
    reg drct_ready0, drct_ready1;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            deferred_valid <= 0;
            deferred_addr <= 0;
            cpu_valid0 <= 0;
            cpu_valid1 <= 0;
            offset0 <= 0;
            offset1 <= 0;
            drct_ready0 <= 0;
            drct_ready1 <= 0;
        end else begin
            if (drct_access && cpu_rd) begin
                deferred_valid <= 1;
                deferred_addr <= cpu_addr;
            end else if (issue_cpu && deferred_valid) begin
                deferred_valid <= 0;
            end
            cpu_valid0 <= issue_cpu;
            cpu_valid1 <= cpu_valid0;
            if (issue_cpu) offset0 <= issue_addr[3:0];
            offset1 <= offset0;
            drct_ready0 <= drct_access && !drct_wr;
            drct_ready1 <= drct_ready0;
        end
    end
    assign cpu_ready = cpu_valid1;
    assign cpu_rdata = wideq[offset1*8 +: 8];
    assign drct_ready = drct_ready1;
endmodule
