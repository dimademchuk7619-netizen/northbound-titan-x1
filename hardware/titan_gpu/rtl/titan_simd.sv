module titan_simd #(parameter LANES=8)(
 input wire clk, rst, valid_in,
 input wire [2:0] op,
 input wire [LANES-1:0] mask,
 input wire [LANES*32-1:0] a,b,
 output reg valid_out,
 output reg [LANES*32-1:0] result
);
 genvar i;
 always @(posedge clk) begin
   if(rst) valid_out<=0; else valid_out<=valid_in;
 end
 generate for(i=0;i<LANES;i=i+1) begin: lane
   wire [31:0] x=a[i*32+:32], y=b[i*32+:32];
   always @(posedge clk) begin
     if(rst) result[i*32+:32]<=0;
     else if(valid_in) begin
       if(!mask[i]) result[i*32+:32]<=0;
       else case(op)
         0: result[i*32+:32]<=x+y;
         1: result[i*32+:32]<=x-y;
         2: result[i*32+:32]<=x*y;
         3: result[i*32+:32]<=x&y;
         4: result[i*32+:32]<=x|y;
         5: result[i*32+:32]<=x^y;
         6: result[i*32+:32]<=x<y?x:y;
         7: result[i*32+:32]<=x>y?x:y;
       endcase
     end
   end
 end endgenerate
endmodule
