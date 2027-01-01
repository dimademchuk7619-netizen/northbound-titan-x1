module titan_depth_tb #(parameter BOUNDED=1, parameter QUAD=1);
 integer elapsed;
 reg clk=0,rst=1,start=0;
 always #5 clk=~clk;
 reg [95:0] rom[0:164];
 reg [35:0] reference[0:10239];
 integer base=0,scene,i,cycles=0,count,fd,reads;
 wire [4:0] index;
 wire valid,ready,done,last,out_valid;
 wire [23:0] rgb,out_rgb;
 wire [11:0] depth;
 wire push=(cycles%7!=2);
 wire take=(cycles%5>=2);
 titan_depth #(.BOUNDED(BOUNDED),.QUAD(QUAD)) dut(clk,rst,start,rom[base][4:0],index,rom[base+1+index],
                 valid,ready && push,rgb,depth,done);
 titan_frame frame(clk,rst,rgb,valid && push,take,ready,out_valid,last,out_rgb);
 reg stalled=0, completed;
 reg [35:0] prev;
 initial begin
   $readmemh("depth_rom.hex",rom);
   $readmemh("depth_ref.hex",reference);
   fd=$fopen("crystal.ppm","w");
   if(!fd) $fatal(1,"open");
   $fdisplay(fd,"P3\n64 32\n255");
   repeat(2) @(negedge clk);
   rst=0; start=1;
   @(negedge clk); start=0;
   repeat(3100) @(negedge clk);
   rst=1;
   @(negedge clk);
   if(valid!==0 || done!==0) $fatal(1,"abort");
   rst=0;
   for(scene=0;scene<5;scene=scene+1) begin
     base=33*scene;
     count=0; reads=0; elapsed=0;
     start=1;
     @(negedge clk); start=0;
     while(reads<2048) begin
       @(posedge clk);
       if(count==0) begin
         if(valid && ready && push) $display("RASTER %0d %0d",scene,elapsed);
         else elapsed=elapsed+1;
       end
       if(stalled && (valid!==1 || prev!=={depth,rgb})) $fatal(1,"unstable");
       stalled=valid && !(ready && push);
       prev={depth,rgb};
       completed=valid && ready && push && count==2047;
       if(valid && ready && push) begin
         i=2048*scene+count;
         if(count>=2048 || (^prev)===1'bx || prev!==reference[i])
           $fatal(1,"scene %d xy %d %d got %h want %h",scene,count%64,count/64,prev,reference[i]);
         count=count+1;
       end
       if(out_valid && take) begin
         if(out_rgb!==reference[scene*2048+reads][23:0] || last!==(reads==2047))
           $fatal(1,"frame readback %d",reads);
         if(scene==0) $fdisplay(fd,"%0d %0d %0d",out_rgb[23:16],out_rgb[15:8],out_rgb[7:0]);
         reads=reads+1;
       end
       @(negedge clk); cycles=cycles+1;
       if(done!==completed) $fatal(1,"done");
     end
     if(count!=2048 || ready!==1) $fatal(1,"boundary");
   end
   $fclose(fd);
   $display("PASS: 10240 inverse-depth/RGB samples and 10240 readbacks across 5 frames");
   $finish;
 end
 initial begin #6000000; $fatal(1,"timeout"); end
endmodule
