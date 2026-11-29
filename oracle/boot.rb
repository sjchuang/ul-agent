# 在本機載入原版 Unlight 規則引擎（不啟動網路伺服器）
SERVER = File.expand_path("../reference/Unlight/app/server", __dir__)
$LOAD_PATH.unshift File.join(__dir__, "stubs")
$LOAD_PATH.unshift File.join(SERVER, "src")
pids = File.join(SERVER, "bin/pids")
Dir.mkdir(pids) unless Dir.exist?(pids)
require 'rubygems'
require 'sequel'
require 'unlight'
Unlight::CharaCardSlotInventory.include(InlineParamOps)
