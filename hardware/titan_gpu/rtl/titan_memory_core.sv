// One outstanding request. Hold valid and payload until valid && ready.
// addr is a vector index (128 bytes). Write each vector before reading it.
// Reset cancels outstanding commands and clears registers, preserving RAM.
// 0 host write, 1 host read, 2 RAM->dst, 3 src_a->RAM, 4 SIMD.
// mask applies to SIMD only. Reserved commands complete with error.
module titan_memory_core(
 input wire clk, rst, valid,
 output wire ready,
 input wire [2:0] cmd, op, dst, src_a, src_b,
 input wire [5:0] addr,
 input wire [31:0] mask,
 input wire [1023:0] data_in,
 output reg [1023:0] data_out,
 output reg done, error
);
 localparam IDLE=0, READBACK=1, LOAD=2, STORE=3, WAIT_CORE=4;
 reg [2:0] state, saved_dst;
 reg [5:0] saved_addr;
 reg [1023:0] ram[0:63];
 reg [1023:0] read_buffer;
 wire core_ready, core_done;
 wire [1023:0] core_out;
 assign ready = !rst && state==IDLE && core_ready;
 wire accept = valid && ready;
 wire issue = (accept && (cmd==3 || cmd==4)) || state==LOAD;
 wire [1:0] core_cmd = state==LOAD ? 2'd0 : cmd==3 ? 2'd2 : 2'd1;

 titan_core core(
   .clk(clk), .rst(rst), .cmd_valid(issue), .cmd_ready(core_ready),
   .cmd(core_cmd), .op(op), .dst(state==LOAD ? saved_dst : dst),
   .src_a(src_a), .src_b(src_b), .mask(mask), .data_in(read_buffer),
   .data_out(core_out), .done(core_done)
 );

 // Synchronous single-port scratchpad with registered read data.
 wire storing = state==STORE && core_done;
 wire [5:0] index = storing ? saved_addr : addr;
 always @(posedge clk) begin
   if (!rst) begin
     if (storing || (accept && cmd==0))
       ram[index] <= storing ? core_out : data_in;
     else if (accept && (cmd==1 || cmd==2))
       read_buffer <= ram[index];
   end
 end

 always @(posedge clk) begin
   done <= 0;
   error <= 0;
   if (rst) begin
     state <= IDLE;
     data_out <= 0;
   end else case (state)
     IDLE: if (accept) case (cmd)
       0: done <= 1;
       1: state <= READBACK;
       2: begin saved_dst <= dst; state <= LOAD; end
       3: begin saved_addr <= addr; state <= STORE; end
       4: state <= WAIT_CORE;
       default: begin error <= 1; done <= 1; end
     endcase
     READBACK: begin data_out <= read_buffer; done <= 1; state <= IDLE; end
     LOAD: if (core_ready) state <= WAIT_CORE;
     STORE, WAIT_CORE: if (core_done) begin done <= 1; state <= IDLE; end
     default: state <= IDLE;
   endcase
 end
endmodule
