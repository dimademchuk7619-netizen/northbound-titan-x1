module titan_memory_core_tb;
 reg clk=0, rst=1, valid=0;
 always #5 clk=~clk;
 wire ready, done, error;
 reg [2:0] cmd, op=0, dst, src_a, src_b;
 reg [5:0] addr;
 reg [31:0] mask;
 reg [1023:0] data_in;
 wire [1023:0] data_out;
 titan_memory_core dut(.*);
 reg [1023:0] model[0:63];
 integer i,j,n=0;
 task automatic send(input [2:0] c, input [5:0] row, input [2:0] rd);
   integer cycles;
   begin
     @(negedge clk);
     if(ready!==1) $fatal(1,"not ready");
     valid=1; cmd=c; addr=row; dst=rd; src_a=rd; src_b=7;
     data_in=model[row];
     @(posedge clk); #1;
     valid=0; cmd=0; addr=0; dst=0; src_a=0; data_in='x;
     cycles=0;
     while(done!==1) begin
       if(ready!==0 || cycles>=4) $fatal(1,"bad handshake %d",c);
       @(posedge clk); #1; cycles=cycles+1;
     end
     if(error!==(c>4) || ready!==1) $fatal(1,"completion %d",c);
     if(c==1) begin
       if(data_out!==model[row]) $fatal(1,"row mismatch %d",row);
       n=n+1;
     end
   end
 endtask
 initial begin
   repeat(2) @(posedge clk);
   @(negedge clk); rst=0;
   for(i=0;i<64;i=i+1) begin
     for(j=0;j<32;j=j+1) model[i][j*32+:32]=$random;
     send(0,i,0);
   end
   for(i=63;i>=0;i=i-1) send(1,i,0);
   send(2,0,6); send(2,63,7);
   mask=32'ha5a55a5a;
   send(4,0,6); // in-place masked addition
   send(3,31,6);
   for(j=0;j<32;j=j+1)
     model[31][j*32+:32]=mask[j] ? model[0][j*32+:32]+model[63][j*32+:32] : 0;
   for(i=5;i<8;i=i+1) send(i,31,0);
   // Abort a store before writeback. RAM must survive reset.
   @(negedge clk); valid=1; cmd=3; src_a=6; addr=63;
   @(posedge clk); #1;
   if(ready!==0 || done!==0) $fatal(1,"store never started");
   @(negedge clk); rst=1; valid=0;
   @(posedge clk); #1;
   if(done!==0 || ready!==0) $fatal(1,"reset");
   @(negedge clk); rst=0;
   for(i=0;i<64;i=i+1) send(1,i,0);
   send(3,31,6); model[31]=0; send(1,31,0);
   $display("PASS: %0d full vector comparisons, masked add, invalid commands and reset",n);
   $finish;
 end
 initial begin #50000; $fatal(1,"timeout"); end
endmodule
