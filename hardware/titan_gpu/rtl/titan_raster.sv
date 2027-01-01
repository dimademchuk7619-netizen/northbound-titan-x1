// Screen space: +x right, +y down. Sample at (x+1/2,y+1/2).
// The doubled sample and edge products fit in signed 19 bits:
// |delta| <= 255, |2*sample-2*vertex| <= 383, |cross| <= 195330.
module titan_coverage(
 input wire [5:0] x,
 input wire [4:0] y,
 input wire signed [7:0] ax,ay,bx,by,cx,cy,
 output wire hit
);
 function automatic signed [18:0] cross2(
   input signed [8:0] dx,dy, input signed [9:0] px,py);
   cross2 = dx*py - dy*px;
 endfunction
 wire signed [8:0] abx=bx-ax, aby=by-ay;
 wire signed [8:0] bcx=cx-bx, bcy=cy-by;
 wire signed [8:0] cax=ax-cx, cay=ay-cy;
 wire signed [9:0] sx = {3'b0,x,1'b1};
 wire signed [9:0] sy = {4'b0,y,1'b1};
 wire signed [18:0] area = cross2(abx,aby,cx-ax,cy-ay);

 // Reverse the tie break as well as the sign for reversed winding.
 function automatic inside_edge(
   input signed [8:0] dx,dy, input signed [7:0] vx,vy,
   input signed [9:0] u,v, input reverse);
   reg signed [18:0] distance2;
   reg inclusive;
   begin
     distance2 = cross2(dx,dy,u-(vx<<<1),v-(vy<<<1));
     inclusive = dy<0 || (dy==0 && dx>0);
     inside_edge = (distance2==0) ? (inclusive ^ reverse) :
                                    (distance2[18] == reverse);
   end
 endfunction
 assign hit = area!=0 &&
   inside_edge(abx,aby,ax,ay,sx,sy,area[18]) &&
   inside_edge(bcx,bcy,bx,by,sx,sy,area[18]) &&
   inside_edge(cax,cay,cx,cy,sx,sy,area[18]);
endmodule

// External combinational scene ROM, indexed from zero. Keep the scene
// and last_index stable through the final pixel transfer. Later faces win.
module titan_raster(
 input wire clk,rst,start,
 input wire [4:0] last_index,
 output reg [4:0] index,
 input wire [71:0] face,
 input wire [23:0] background,
 output wire busy,
 output reg done,
 output reg [23:0] rgb,
 output reg valid,
 input wire ready
);
 reg [5:0] x;
 reg [4:0] y;
 reg running;
 wire hit;
 titan_coverage coverage(x,y,face[71:64],face[63:56],face[55:48],
                         face[47:40],face[39:32],face[31:24],hit);
 assign busy = running;
 always @(posedge clk) begin
   done <= 0;
   if(rst) begin
     running <= 0;
     valid <= 0;
     index <= 0;
     x <= 0;
     y <= 0;
     rgb <= 0;
   end else if(!running) begin
     if(start) begin
       running <= 1;
       rgb <= background;
     end
   end else if(!valid) begin
     if(hit) rgb <= face[23:0];
     if(index==last_index) valid <= 1;
     else index <= index+1'b1;
   end else if(ready) begin
     valid <= 0;
     index <= 0;
     rgb <= background;
     x <= x+1'b1;
     if(&x) begin
       y <= y+1'b1;
       if(&y) begin
         running <= 0;
         done <= 1;
       end
     end
   end
 end
endmodule
