// Camera looks along +Z, +Y down. 32-pixel focal length.
// One shared projection unit. Coordinates truncate toward zero before offset.
module titan_project(input wire signed [7:0] x,y, input wire [7:0] z,
 output wire signed [7:0] u,v, output wire [11:0] inv, output wire ok);
 wire signed [14:0] denom = (z==0) ? 15'sd1 : {7'd0,z};
 wire signed [14:0] px = 15'sd32 + (x * 15'sd32) / denom;
 wire signed [14:0] py = 15'sd16 + (y * 15'sd32) / denom;
 assign ok = z!=0 && px>=-128 && px<=127 && py>=-128 && py<=127;
 assign u = px[7:0];
 assign v = py[7:0];
 assign inv = 12'd4095 / (z==0 ? 8'd1 : z);
endmodule

// Combinational ROM: three packed (signed x, signed y, unsigned z) vertices,
// RGB888. Hold last_index and ROM stable until done. Strict greater inverse
// depth wins, equal quantized depths retain the first fragment.
module titan_depth #(parameter BOUNDED=1, parameter QUAD=1)(
 input wire clk,rst,start,
 input wire [4:0] last_index,
 output reg [4:0] index,
 input wire [95:0] face,
 output wire valid,
 input wire ready,
 output wire [23:0] rgb,
 output wire [11:0] depth,
 output reg done
);
 localparam IDLE=0,CLEAR=1,A=2,B=3,C=4,READ=5,TEST=6,NEXT_FACE=7,
            FETCH=8,EMIT=9,BOX=10;
 reg [3:0] state;
 reg [10:0] pos;
 wire [5:0] x=pos[5:0];
 wire [4:0] y=pos[10:6];
 wire [23:0] vertex = state==A ? face[95:72] :
                       state==B ? face[71:48] : face[47:24];
 wire signed [7:0] u,v;
 wire [11:0] inv;
 wire ok;
 titan_project project(vertex[23:16],vertex[15:8],vertex[7:0],u,v,inv,ok);
 reg signed [7:0] ax,ay,bx,by,cx,cy;
 reg [11:0] za,zb,zc;
 // Pixel centers are half-integers: the maximum vertex is exclusive.
 function automatic signed [7:0] lo(input signed [7:0] a,b,c);
   lo = a<b ? (a<c ? a:c) : (b<c ? b:c);
 endfunction
 function automatic signed [7:0] hi(input signed [7:0] a,b,c);
   hi = a>b ? (a>c ? a:c) : (b>c ? b:c);
 endfunction
 wire signed [7:0] xmin=lo(ax,bx,cx), ymin=lo(ay,by,cy);
 wire signed [7:0] xmax=hi(ax,bx,cx), ymax=hi(ay,by,cy);
 wire signed [7:0] left_x=xmin<0 ? 8'sd0 : xmin;
 wire signed [7:0] top_y=ymin<0 ? 8'sd0 : ymin;
 wire signed [7:0] right_x=xmax>64 ? 8'sd64 : xmax;
 wire signed [7:0] bottom_y=ymax>32 ? 8'sd32 : ymax;
 reg [5:0] first_x,last_x;
 reg [4:0] last_y;
 // Absolute doubled edge areas are barycentric weights inside the face.
 function automatic [18:0] weight(
   input signed [7:0] x0,y0,x1,y1,
   input signed [9:0] sx,sy);
   reg signed [8:0] dx,dy;
   reg signed [9:0] rx,ry;
   reg signed [18:0] w;
   begin
     dx=x1-x0; dy=y1-y0;
     rx=sx-(x0<<<1); ry=sy-(y0<<<1);
     w=dx*ry-dy*rx;
     weight=w<0 ? -w : w;
   end
 endfunction
 // Four adjacent pixels per memory word. Scalar mode preserves R07.
 localparam SHIFT=(QUAD && BOUNDED) ? 2 : 0;
 localparam WIDTH=1<<SHIFT;
 localparam [5:0] ALIGN=WIDTH-1;
 reg [36*WIDTH-1:0] pixels[0:(2048/WIDTH)-1];
 reg [36*WIDTH-1:0] fetched;
 wire [36*WIDTH-1:0] merged;
 wire [35:0] sample_word=fetched >> (36*(pos & ALIGN));
 genvar k;
 generate for(k=0;k<WIDTH;k=k+1) begin: lanes
   wire [5:0] lane_x=x+k;
   wire hit;
   titan_coverage coverage(lane_x,y,ax,ay,bx,by,cx,cy,hit);
   wire signed [9:0] sx={3'b0,lane_x,1'b1}, sy={4'b0,y,1'b1};
   wire [18:0] wa=weight(bx,by,cx,cy,sx,sy);
   wire [18:0] wb=weight(cx,cy,ax,ay,sx,sy);
   wire [18:0] wc=weight(ax,ay,bx,by,sx,sy);
   wire [19:0] total=wa+wb+wc;
   wire [31:0] numerator=wa*za+wb*zb+wc*zc;
   wire [11:0] candidate=numerator/(total==0 ? 20'd1 : total);
   wire [35:0] prior=fetched[36*k+:36];
   assign merged[36*k+:36]=(hit && candidate>prior[35:24]) ?
                            {candidate,face[23:0]} : prior;
 end endgenerate
 // Coverage masks the padding at both ends of a rounded span.
 always @(posedge clk) begin
   if(!rst) case(state)
     CLEAR: pixels[pos[10:SHIFT]] <= {WIDTH{36'h0000b1229}};
     READ,FETCH: fetched <= pixels[pos[10:SHIFT]];
     TEST: pixels[pos[10:SHIFT]] <= merged;
   endcase
 end
 assign valid = !rst && state==EMIT;
 assign rgb = sample_word[23:0];
 assign depth = sample_word[35:24];
 always @(posedge clk) begin
   done<=0;
   if(rst) begin
     state<=IDLE; pos<=0; index<=0;
   end else case(state)
     IDLE: if(start) begin state<=CLEAR; pos<=0; index<=0; end
     CLEAR: begin pos<=pos+WIDTH; if(&pos[10:SHIFT]) state<=A; end
     A: begin ax<=u; ay<=v; za<=inv; state<=ok ? B : NEXT_FACE; end
     B: begin bx<=u; by<=v; zb<=inv; state<=ok ? C : NEXT_FACE; end
     C: begin cx<=u; cy<=v; zc<=inv; state<=ok ? (BOUNDED ? BOX : READ) : NEXT_FACE; end
     BOX: begin
       if(left_x>=right_x || top_y>=bottom_y) state<=NEXT_FACE;
       else begin
         first_x<=left_x[5:0] & ~ALIGN;
         last_x<=(right_x-1) & ~ALIGN;
         last_y<=bottom_y-1;
         pos<={top_y[4:0],(left_x[5:0] & ~ALIGN)};
         state<=READ;
       end
     end
     READ: state<=TEST;
     TEST: if(BOUNDED) begin
       if(x==last_x && y==last_y) begin pos<=0; state<=NEXT_FACE; end
       else begin
         pos<=x==last_x ? {y+5'd1,first_x} : pos+WIDTH;
         state<=READ;
       end
     end else begin pos<=pos+1'b1; state<=(&pos) ? NEXT_FACE : READ; end
     NEXT_FACE: if(index==last_index) state<=FETCH;
                else begin index<=index+1'b1; state<=A; end
     FETCH: state<=EMIT;
     EMIT: if(ready) begin
       pos<=pos+1'b1;
       if(&pos) begin state<=IDLE; done<=1; end
       else state<=FETCH;
     end
     default: state<=IDLE;
   endcase
 end
endmodule
