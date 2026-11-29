# memcached 的替身：用 Hash 實作 Dalli::Client 介面
module Dalli
  class Client
    def initialize(*_a); @h = {}; end
    def get(k); @h[k]; end
    def set(k, v, *_a); @h[k] = v; true; end
    def add(k, v, *_a); @h.key?(k) ? false : (@h[k] = v; true); end
    def delete(k); @h.delete(k); true; end
    def fetch(k, *_a); @h.key?(k) ? @h[k] : (@h[k] = yield); end
    def flush_all; @h.clear; true; end
    alias flush flush_all
    def incr(k, n = 1, *_a); @h[k] = (@h[k] || 0) + n; end
    def decr(k, n = 1, *_a); @h[k] = (@h[k] || 0) - n; end
  end
end
