module titan_frame_tb;
 reg clk=0,rst=1,in_valid=0,out_ready=0;
 always #5 clk=~clk;
 integer sent=0,received=0,tick=0,fd;
 wire [23:0] sunset,rgb_out;
 wire in_ready,out_valid,last;
 wire [23:0] rgb_in = sent<2048 ? sunset : (sent*7919) & 24'hffffff;
 titan_sunset source_pixel(sent[5:0],sent[10:6],sunset);
 titan_frame dut(.*);
 reg [23:0] expected[0:4095];
 reg held=0;
 reg [24:0] prior;
 initial begin
   fd=$fopen("sunset.ppm","w");
   if(!fd) $fatal(1,"open");
   $fdisplay(fd,"P3\n64 32\n255");
   repeat(2) @(negedge clk);
   rst=0; in_valid=1;
   repeat(110) @(negedge clk);
   rst=1; in_valid=0;
   @(negedge clk);
   if(out_valid!==0 || in_ready!==0) $fatal(1,"reset");
   rst=0;
   while(received<4096) begin
     tick=tick+1;
     in_valid=(sent<4096 && tick%7!=0);
     out_ready=(tick%5>1);
     @(posedge clk);
     if(held && (out_valid!==1 || {last,rgb_out}!==prior)) $fatal(1,"unstable");
     held=out_valid && !out_ready;
     prior={last,rgb_out};
     if(in_ready && in_valid) begin
       expected[sent]=rgb_in;
       sent<=sent+1;
     end
     if(out_valid && out_ready) begin
       if(received>=sent || rgb_out!==expected[received] ||
          last!==(received%2048==2047)) $fatal(1,"pixel %d",received);
       if(received<2048)
         $fdisplay(fd,"%0d %0d %0d",rgb_out[23:16],rgb_out[15:8],rgb_out[7:0]);
       received=received+1;
     end
     @(negedge clk);
   end
   $fclose(fd);
   if(sent!=4096 || in_ready!==1) $fatal(1,"frame boundary");
   $display("PASS: 4096 RGB pixels, two frames, stalls and partial reset");
   $finish;
 end
 initial begin #300000; $fatal(1,"timeout"); end
endmodule
