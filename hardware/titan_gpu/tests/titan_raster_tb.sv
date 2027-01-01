module titan_raster_tb;
 reg clk=0,rst=1,start=0;
 always #5 clk=~clk;
 reg [71:0] rom[0:32];
 reg [23:0] reference[0:2047];
 reg [67:0] points[0:20479];
 reg [67:0] p;
 wire hit;
 titan_coverage probe(p[17:12],p[8:4],p[67:60],p[59:52],p[51:44],
                      p[43:36],p[35:28],p[27:20],hit);
 wire [4:0] index;
 wire [23:0] rgb,out_rgb;
 wire busy,done,valid,ready,out_valid,last;
 integer cycle=0, sent=0, count=0, fd,i;
 wire enable = cycle%7!=2;
 wire take = cycle%5!=1;
 titan_raster render(clk,rst,start,rom[0][4:0],index,rom[index+1],
                     24'h101020,busy,done,rgb,valid,ready && enable);
 titan_frame frame(clk,rst,rgb,valid && enable,take,ready,out_valid,last,out_rgb);
 reg stalled=0,expect_done=0;
 reg [23:0] previous;
 initial begin
   $readmemh("faces.hex",rom);
   $readmemh("pixels.hex",reference);
   $readmemh("points.hex",points);
   for(i=0;i<20480;i=i+1) begin
     p=points[i]; #1;
     if(hit!==p[0] || (^p)===1'bx) $fatal(1,"edge vector %d %h",i,p);
   end
   $display("PASS: 20480 coverage checks");
   fd=$fopen("sail.ppm","w");
   if(!fd) $fatal(1,"open");
   $fdisplay(fd,"P3\n64 32\n255");
   @(negedge clk); rst=0; start=1;
   @(negedge clk); start=0;
   while(count<2048) begin
     @(posedge clk);
     if(stalled && (valid!==1 || rgb!==previous)) $fatal(1,"unstable");
     stalled=valid && !(ready && enable);
     previous=rgb;
     expect_done=valid && ready && enable && sent==2047;
     if(valid && ready && enable) begin
       if((^rgb)===1'bx || rgb!==reference[sent]) $fatal(1,"raster %d",sent);
       sent=sent+1;
     end
     if(sent==2048 && !out_valid && count==0 && busy && !valid)
       $fatal(1,"extra pixel");
     if(out_valid && take) begin
       if(out_rgb!==reference[count] || last!==(count==2047))
         $fatal(1,"readback %d",count);
       $fdisplay(fd,"%0d %0d %0d",out_rgb[23:16],out_rgb[15:8],out_rgb[7:0]);
       count=count+1;
     end
     @(negedge clk); cycle=cycle+1;
     if(done!==expect_done) $fatal(1,"done pulse");
   end
   $fclose(fd);
   if(sent!=2048 || busy || !ready) $fatal(1,"completion");
   $display("PASS: 2048 raster and 2048 framebuffer RGB comparisons");
   $finish;
 end
 initial begin #2000000; $fatal(1,"timeout"); end
endmodule
