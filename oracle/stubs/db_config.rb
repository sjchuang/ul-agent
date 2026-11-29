require 'logger'
module Unlight
  $SERVER_NAME ||= "oracle"
  STORE_TYPE = :sqlite3
  MEMCACHE_CONFIG = 'localhost:11211'
  MEMCACHE_OPTIONS = { :timeout => 1, :namespace => 'unlight' }
  MYSQL_CONFIG = {}
end
