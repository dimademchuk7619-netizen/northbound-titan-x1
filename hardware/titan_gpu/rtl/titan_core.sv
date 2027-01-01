module titan_core(
 input wire clk,rst,cmd_valid,
 output wire cmd_ready,
 input wire [1:0] cmd,
 input wire [2:0] op,
 input wire [2:0] dst,src_a,src_b,
 input wire [31:0] mask,
 input wire [1023:0] data_in,
 output reg [1023:0] data_out,
 output reg done
);
 reg [1023:0] regs[0:7];
 reg busy;
 reg [2:0] pending;
 wire alu_valid;
 wire [1023:0] alu_result;
 assign cmd_ready=!busy && !rst;
 titan_simd #(.LANES(32)) alu(clk,rst,cmd_valid && cmd_ready && cmd==1,op,mask,regs[src_a],regs[src_b],alu_valid,alu_result);
 integer i;
 always @(posedge clk) begin
   if(rst) begin
     busy<=0;done<=0;pending<=0;data_out<=0;
     for(i=0;i<8;i=i+1) regs[i]<=0;
   end else begin
     done<=0;
     if(busy && alu_valid) begin
       regs[pending]<=alu_result;busy<=0;done<=1;
     end else if(cmd_valid && cmd_ready) begin
       case(cmd)
         0: begin regs[dst]<=data_in;done<=1;end
         1: begin pending<=dst;busy<=1;end
         2: begin data_out<=regs[src_a];done<=1;end
         3: begin done<=1;end
       endcase
     end
   end
 end
endmodule
