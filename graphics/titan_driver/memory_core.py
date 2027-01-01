"""R03 reference allocator: offsets only, not physical Vulkan allocations."""
class MemoryCore:
    def __init__(self, budget):
        if type(budget) is not int or budget <= 0:
            raise ValueError("invalid budget")
        self.budget = budget
        self.free = [(0, budget)]
        self.live = {}
        self.serial = 0
        self.peak = 0

    @property
    def used(self):
        return sum(size for _, size in self.live.values())

    def allocate(self, size, alignment=256):
        if type(size) is not int or type(alignment) is not int or size <= 0 or alignment <= 0 or alignment & (alignment-1):
            raise ValueError("invalid size or alignment")
        for i, (start, length) in enumerate(self.free):
            offset = (start + alignment - 1) & ~(alignment - 1)
            end = offset + size
            if end > start + length:
                continue
            self.free[i:i+1] = [(a,b) for a,b in [(start,offset-start),(end,start+length-end)] if b]
            self.serial += 1
            self.live[self.serial] = (offset,size)
            self.peak = max(self.peak,self.used)
            return self.serial, offset
        raise MemoryError("arena budget or contiguous space exhausted")

    def release(self, handle):
        start,size = self.live.pop(handle)
        merged = []
        for a,b in sorted(self.free + [(start,size)]):
            if merged and merged[-1][0]+merged[-1][1] == a:
                x,y = merged[-1]
                merged[-1] = (x,y+b)
            else:
                merged.append((a,b))
        self.free = merged
