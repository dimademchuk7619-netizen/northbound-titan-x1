module titan_core_tb;
 reg clk=0;always #5 clk=~clk;
 reg rst=1,cmd_valid=0;
 wire cmd_ready,done;
 reg [1:0] cmd;
 reg [2:0] op,dst,src_a,src_b;
 reg [31:0] mask;
 reg [1023:0] data_in;
 wire [1023:0] data_out;
 titan_core dut(clk,rst,cmd_valid,cmd_ready,cmd,op,dst,src_a,src_b,mask,data_in,data_out,done);
 task issue(input [1:0] c);
 begin
   @(negedge clk); if(!cmd_ready) $fatal(1,"not ready");
   cmd=c;cmd_valid=1;
   @(posedge clk);#1;
   if(c==1 && cmd_ready) $fatal(1,"busy missing");
   @(negedge clk);cmd_valid=0;
   if(c==1) begin @(posedge clk);#1;end
   if(!done || !cmd_ready) $fatal(1,"completion");
 end
 endtask
 integer i,j,k,checks=0;
 reg [31:0] x,y,e;
 reg [1023:0] va,vb;
 initial begin
   @(negedge clk);rst=0;
   for(k=0;k<32;k=k+1) begin
     for(i=0;i<32;i=i+1) begin va[i*32+:32]=$random;vb[i*32+:32]=$random;end
     dst=0;data_in=va;issue(0);
     dst=1;data_in=vb;issue(0);
     for(j=0;j<8;j=j+1) begin
       op=j;src_a=0;src_b=1;dst=2;mask=$random;issue(1);
       src_a=2;issue(2);
       for(i=0;i<32;i=i+1) begin
         x=va[i*32+:32];y=vb[i*32+:32];
         case(j)
           0:e=x+y;1:e=x-y;2:e=x*y;3:e=x&y;4:e=x|y;5:e=x^y;6:e=x<y?x:y;7:e=x>y?x:y;
         endcase
         if(!mask[i])e=0;
         if(data_out[i*32+:32]!==e)$fatal(1,"lane %d op %d",i,j);
         checks=checks+1;
       end
     end
   end
   $display("PASS: %d register/dispatch lane checks",checks);$finish;
 end
 initial begin #1000000;$fatal(1,"timeout");end
endmodule
