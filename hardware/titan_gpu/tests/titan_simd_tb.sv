module titan_simd_tb;
 reg clk=0; always #5 clk=~clk;
 reg rst=1, valid_in=0;
 reg [2:0] op;
 reg [7:0] mask;
 reg [255:0] a,b;
 wire valid_out;
 wire [255:0] result;
 titan_simd dut(clk,rst,valid_in,op,mask,a,b,valid_out,result);
 integer i,j,k,checks=0;
 reg [31:0] x,y,expected;
 initial begin
   @(negedge clk); rst=0;
   for(k=0;k<64;k=k+1) begin
     for(j=0;j<8;j=j+1) begin
       @(negedge clk); op=j; mask=k; valid_in=1;
       for(i=0;i<8;i=i+1) begin
         a[i*32+:32]=$random; b[i*32+:32]=$random;
       end
       @(posedge clk); #1;
       if(valid_out!==1) $fatal(1,"valid");
       for(i=0;i<8;i=i+1) begin
         x=a[i*32+:32]; y=b[i*32+:32];
         case(j)
           0: expected=x+y;
           1: expected=x-y;
           2: expected=x*y;
           3: expected=x&y;
           4: expected=x|y;
           5: expected=x^y;
           6: expected=x<y?x:y;
           7: expected=x>y?x:y;
         endcase
         if(!mask[i]) expected=0;
         if(result[i*32+:32]!==expected) $fatal(1,"lane %d op %d",i,j);
         checks=checks+1;
       end
     end
   end
   @(negedge clk); valid_in=0;
   @(posedge clk); #1; if(valid_out!==0) $fatal(1,"idle");
   $display("PASS: %d lane checks",checks); $finish;
 end
endmodule
