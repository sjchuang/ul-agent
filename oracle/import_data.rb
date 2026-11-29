# 把 data/csv/ja/*.csv 匯入原版引擎的 sqlite 資料庫（只需要跑一次）
require 'csv'
require_relative 'boot'
require 'sequel/extensions/inflector'

dir = File.join(SERVER, "data/csv/ja")
Dir[File.join(dir, "*.csv")].sort.each do |path|
  name = File.basename(path, ".csv").singularize   # ActionCards -> ActionCard
  model = Unlight.const_get(name) rescue nil
  unless model && model.respond_to?(:table_name)
    puts "skip #{name}"
    next
  end
  table = model.table_name
  cols = Unlight::DB.schema(table).map { |c| c[0].to_s }
  Unlight::DB[table].delete
  rows = CSV.read(path, headers: true, encoding: "UTF-8")
  Unlight::DB.transaction do
    rows.each do |r|
      h = {}
      r.to_h.each { |k, v| h[k.to_sym] = v if cols.include?(k) && !v.nil? }
      Unlight::DB[table].insert(h)
    end
  end
  puts "#{name}: #{rows.size}"
end
