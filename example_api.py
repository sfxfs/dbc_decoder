from dbc_decoder import DBCDecoder

# 基本使用
decoder = DBCDecoder("put_on_your_own_file.dbc")

# 查看摘要
decoder.print_summary()

# 导出文件
decoder.save_as_json("output.json")
decoder.save_as_text("output.txt")
decoder.save_as_csv("output.csv")