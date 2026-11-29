# 與 ulbot/engine/rng.py 相同的亂數產生器；harness 會用它取代 Kernel#rand、Array#shuffle/sample。
class UlRng
  MASK = (1 << 64) - 1
  attr_accessor :dice, :calls

  def initialize(seed = 0, dice = nil)
    @state = seed & MASK
    @dice = (dice || []).dup
    @calls = 0
  end

  def next_u
    @state = (@state + 0x9E3779B97F4A7C15) & MASK
    z = @state
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
    z ^= z >> 31
    @calls += 1
    (z >> 11) / (1 << 53).to_f
  end

  def rand(n = 0)
    case n
    when Range
      len = n.end - n.begin + (n.exclude_end? ? 0 : 1)
      n.begin + (next_u * len).to_i
    when Float
      n == 0 ? next_u : next_u * n
    when nil
      next_u
    else
      n.to_i == 0 ? next_u : (next_u * n.to_i).to_i
    end
  end

  def dice_roll
    @dice.empty? ? rand(6) : @dice.shift
  end

  def shuffle(a)
    a = a.dup
    (a.size - 1).downto(1) do |i|
      j = rand(i + 1)
      a[i], a[j] = a[j], a[i]
    end
    a
  end

  def sample(a, k = nil)
    return (a.empty? ? nil : a[rand(a.size)]) if k.nil?
    shuffle(a)[0, k]
  end
end

$UL_RNG = UlRng.new(0)

module Kernel
  def rand(n = 0)
    $UL_RNG.rand(n)
  end
  module_function :rand
end

class Random
  def self.rand(n = 0)
    $UL_RNG.rand(n)
  end
end

class Array
  def shuffle(*_a)
    $UL_RNG.shuffle(self)
  end

  def shuffle!(*_a)
    replace($UL_RNG.shuffle(self))
  end

  def sample(k = nil, *_a)
    k.is_a?(Integer) ? $UL_RNG.sample(self, k) : $UL_RNG.sample(self)
  end
end
