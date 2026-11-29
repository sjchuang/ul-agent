# RubyInline 的替身：原版只在 CharaCardSlotInventory 用 C 寫了 4 個位元運算函式，
# 這裡讓 `inline` 變成 no-op，並以純 Ruby 實作同樣的函式。
class Module
  def inline(*_a); end
end

module InlineParamOps
  M64 = (1 << 64) - 1
  M32 = (1 << 32) - 1

  def param64_to_point(num, bit, shifter)
    x = ((num & M64) & (bit & M64)) >> shifter
    x &= 0xFFFFFFFF
    s = (x >> 7) & 1
    ret = x & 127
    s == 1 ? -ret : ret
  end

  def point_to_param64(num, p, bit, shifter)
    n = (num & M64) & (~bit & M64)
    m = ((p & M64) << shifter) & M64
    m | n
  end

  def point_to_param32(num, p, bit, shifter)
    n = (num & M32) & (~bit & M32)
    m = ((p & M32) << shifter) & M32
    m | n
  end

  def param32_to_point(num, bit, shifter)
    ((num & M32) & (bit & M32)) >> shifter
  end
end
