// 64x32 RGB888 input and output, raster order. Single buffered.
// A beat transfers on valid && ready. Reset discards a partial frame.
// Each R03 word contains 32 XRGB pixels, leftmost in the low bits.
module titan_frame(
 input wire clk, rst,
 input wire [23:0] rgb_in,
 input wire in_valid, out_ready,
 output wire in_ready, out_valid, last,
 output wire [23:0] rgb_out
);
 localparam FILL=0, WRITE=1, REQUEST=2, WAIT_DATA=3, EMIT=4;
 reg [2:0] state;
 reg [5:0] addr;
 reg [4:0] lane;
 reg [1023:0] buffer_word;
 wire [1023:0] read_word;
 wire ready, done, error;
 assign in_ready = !rst && state==FILL;
 assign out_valid = !rst && state==EMIT;
 assign last = out_valid && (&addr) && (&lane);
 assign rgb_out = read_word[lane*32 +: 24];

 titan_memory_core mem(
   .clk(clk), .rst(rst), .valid(state==WRITE || state==REQUEST),
   .ready(ready), .cmd(state==WRITE ? 3'd0 : 3'd1),
   .op(3'd0), .dst(3'd0), .src_a(3'd0), .src_b(3'd0),
   .addr(addr), .mask(32'd0), .data_in(buffer_word),
   .data_out(read_word), .done(done), .error(error)
 );

 always @(posedge clk) begin
   if(rst) begin
     state <= FILL;
     lane <= 0;
     addr <= 0;
   end else case(state)
     FILL: if(in_valid) begin
       buffer_word[lane*32 +: 32] <= {8'd0,rgb_in};
       lane <= lane + 1'b1;
       if(&lane) state <= WRITE;
     end
     // R03 commits a host write at acceptance, including the last word.
     WRITE: if(ready) begin
       addr <= addr + 1'b1;
       state <= (&addr) ? REQUEST : FILL;
     end
     REQUEST: if(ready) state <= WAIT_DATA;
     WAIT_DATA: if(done) state <= EMIT;
     EMIT: if(out_ready) begin
       lane <= lane + 1'b1;
       if(&lane) begin
         addr <= addr + 1'b1;
         state <= (&addr) ? FILL : REQUEST;
       end
     end
     default: begin state <= FILL; addr <= 0; lane <= 0; end
   endcase
 end
endmodule

// Procedural sunset test pattern. Coordinates are advanced by the sender.
module titan_sunset(input wire [5:0] x, input wire [4:0] y,
                    output reg [23:0] rgb);
 integer dx,dy,left,right;
 reg [7:0] r,g,b;
 // Evaluate even when the initial pixel coordinates stay at zero.
 always_comb begin
   dx = x; dx = dx-39;
   dy = y; dy = dy-13;
   left = x; left = left-12;
   right = x; right = right-56;
   if(left<0) left=-left;
   if(right<0) right=-right;
   r=(y>=20) ? 255 : 40+11*y; g=26+5*y; b=100+3*y;
   rgb={r,g,b};
   if(dx*dx+dy*dy<=36) rgb=24'hfff3af;
   if(y>=10+left/2 || y>=13+right/2) rgb=24'h503364;
   if(y>=15+x/4 || y>=16+(63-x)/3) rgb=24'h201d46;
   if(y>=21) begin
     r=84-5*(y-21); g=61-3*(y-21); b=140-6*(y-21);
     rgb={r,g,b};
     if(dx*dx<=9+(y-21)*3 && (y%2==1) && (x+y)%4!=0)
       rgb=24'hffb875;
   end
 end
endmodule
