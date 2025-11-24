import cantools
import json
from pathlib import Path
from typing import Dict, List, Any
from decimal import Decimal
import argparse
import os
import sys

class DBCJSONEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，处理 cantools 特殊对象"""
    
    def default(self, o):
        # 处理 Decimal 类型
        if isinstance(o, Decimal):
            return float(o)
        
        # 处理 NamedSignalValue 和其他 cantools 对象
        if hasattr(o, '__dict__'):
            return str(o)
        
        # 处理字典类型的 choices
        if isinstance(o, dict):
            return {str(k): str(v) for k, v in o.items()}
        
        return super().default(o)


class DBCDecoder:
    """DBC 文件解码器"""
    
    def __init__(self, dbc_file_path: str):
        """
        初始化解码器
        
        Args:
            dbc_file_path: DBC 文件路径
        """
        self.dbc_file_path = dbc_file_path
        self.db = cantools.database.load_file(dbc_file_path)
        
    def _convert_value(self, value):
        """
        转换值为 JSON 可序列化的格式
        
        Args:
            value: 需要转换的值
            
        Returns:
            转换后的值
        """
        if value is None:
            return None
        
        if isinstance(value, Decimal):
            return float(value)
        
        if isinstance(value, (int, float, str, bool)):
            return value
        
        if isinstance(value, dict):
            return {str(k): str(v) for k, v in value.items()}
        
        if isinstance(value, (list, tuple)):
            return [self._convert_value(item) for item in value]
        
        # 对于其他对象，转换为字符串
        return str(value)
    
    def decode_to_dict(self) -> Dict[str, Any]:
        """
        将 DBC 文件内容解码为字典格式
        
        Returns:
            包含所有消息和信号信息的字典
        """
        result = {
            'version': self._convert_value(self.db.version if hasattr(self.db, 'version') else None),
            'dbc_file': self.dbc_file_path,
            'messages_count': len(self.db.messages),
            'messages': []
        }
        
        # 遍历所有消息
        for message in self.db.messages:
            message_info = {
                'name': message.name,
                'id': hex(message.frame_id),
                'id_decimal': message.frame_id,
                'length': message.length,
                'sender': message.senders[0] if message.senders else None,
                'cycle_time': self._convert_value(message.cycle_time),
                'comment': message.comment if message.comment else '',
                'signals': []
            }
            
            # 遍历消息中的所有信号
            for signal in message.signals:
                # 处理 choices (枚举值)
                choices_dict = None
                if signal.choices is not None:
                    choices_dict = {str(k): str(v) for k, v in signal.choices.items()}
                
                signal_info = {
                    'name': signal.name,
                    'start_bit': signal.start,
                    'length': signal.length,
                    'byte_order': signal.byte_order,
                    'is_signed': signal.is_signed,
                    'scale': self._convert_value(signal.scale),
                    'offset': self._convert_value(signal.offset),
                    'minimum': self._convert_value(signal.minimum),
                    'maximum': self._convert_value(signal.maximum),
                    'unit': signal.unit if signal.unit else '',
                    'choices': choices_dict,
                    'comment': signal.comment if signal.comment else '',
                    'receivers': list(signal.receivers) if signal.receivers else []
                }
                message_info['signals'].append(signal_info)
            
            result['messages'].append(message_info)
        
        return result
    
    def save_as_json(self, output_file: str, indent: int = 2):
        """
        将解码内容保存为 JSON 文件
        
        Args:
            output_file: 输出文件路径
            indent: JSON 缩进空格数
        """
        try:
            data = self.decode_to_dict()
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=indent, ensure_ascii=False, cls=DBCJSONEncoder)
            print(f"✓ JSON 文件已保存到: {output_file}")
        except Exception as e:
            print(f"✗ 保存 JSON 文件失败: {e}")
            raise
    
    def save_as_text(self, output_file: str):
        """
        将解码内容保存为可读的文本文件
        
        Args:
            output_file: 输出文件路径
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"DBC 文件解析结果\n")
                f.write(f"文件路径: {self.dbc_file_path}\n")
                f.write(f"{'='*80}\n\n")
                
                for idx, message in enumerate(self.db.messages, 1):
                    f.write(f"[{idx}] 消息名称: {message.name}\n")
                    f.write(f"    消息 ID: {hex(message.frame_id)} ({message.frame_id})\n")
                    f.write(f"    数据长度: {message.length} 字节\n")
                    f.write(f"    发送节点: {message.senders[0] if message.senders else 'N/A'}\n")
                    
                    if message.cycle_time:
                        f.write(f"    周期时间: {message.cycle_time} ms\n")
                    
                    if message.comment:
                        f.write(f"    注释: {message.comment}\n")
                    
                    f.write(f"\n    信号列表 ({len(message.signals)} 个信号):\n")
                    f.write(f"    {'-'*76}\n")
                    
                    for sig_idx, signal in enumerate(message.signals, 1):
                        f.write(f"    [{sig_idx}] 信号名称: {signal.name}\n")
                        f.write(f"        起始位: {signal.start}, 长度: {signal.length} bits\n")
                        f.write(f"        字节序: {signal.byte_order}\n")
                        f.write(f"        有符号: {'是' if signal.is_signed else '否'}\n")
                        f.write(f"        缩放因子: {signal.scale}, 偏移量: {signal.offset}\n")
                        f.write(f"        范围: [{signal.minimum}, {signal.maximum}]\n")
                        f.write(f"        单位: {signal.unit if signal.unit else 'N/A'}\n")
                        
                        if signal.choices:
                            f.write(f"        枚举值:\n")
                            for key, value in signal.choices.items():
                                f.write(f"          {key}: {value}\n")
                        
                        if signal.comment:
                            f.write(f"        注释: {signal.comment}\n")
                        
                        if signal.receivers:
                            f.write(f"        接收节点: {', '.join(signal.receivers)}\n")
                        
                        f.write("\n")
                    
                    f.write(f"{'='*80}\n\n")
            
            print(f"✓ 文本文件已保存到: {output_file}")
        except Exception as e:
            print(f"✗ 保存文本文件失败: {e}")
            raise
    
    def save_as_csv(self, output_file: str):
        """
        将信号信息保存为 CSV 文件
        
        Args:
            output_file: 输出文件路径
        """
        import csv
        
        try:
            with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                # 写入表头
                writer.writerow([
                    '消息名称', '消息ID(HEX)', '消息ID(DEC)', '消息长度(字节)',
                    '发送节点', '周期(ms)', '信号名称', '起始位', '长度(bits)',
                    '字节序', '有符号', '缩放因子', '偏移量', '最小值', 
                    '最大值', '单位', '枚举值', '接收节点', '信号注释'
                ])
                
                # 写入数据
                for message in self.db.messages:
                    for signal in message.signals:
                        # 处理枚举值
                        choices_str = ''
                        if signal.choices:
                            choices_str = '; '.join([f"{k}={v}" for k, v in signal.choices.items()])
                        
                        writer.writerow([
                            message.name,
                            hex(message.frame_id),
                            message.frame_id,
                            message.length,
                            message.senders[0] if message.senders else '',
                            message.cycle_time if message.cycle_time else '',
                            signal.name,
                            signal.start,
                            signal.length,
                            signal.byte_order,
                            'Yes' if signal.is_signed else 'No',
                            signal.scale,
                            signal.offset,
                            signal.minimum,
                            signal.maximum,
                            signal.unit if signal.unit else '',
                            choices_str,
                            ', '.join(signal.receivers) if signal.receivers else '',
                            signal.comment if signal.comment else ''
                        ])
            
            print(f"✓ CSV 文件已保存到: {output_file}")
        except Exception as e:
            print(f"✗ 保存 CSV 文件失败: {e}")
            raise
    
    def print_summary(self):
        """打印 DBC 文件摘要信息"""
        print(f"\n{'='*60}")
        print(f"DBC 文件摘要")
        print(f"{'='*60}")
        print(f"文件路径: {self.dbc_file_path}")
        print(f"消息数量: {len(self.db.messages)}")
        
        total_signals = sum(len(msg.signals) for msg in self.db.messages)
        print(f"信号总数: {total_signals}")
        
        if self.db.messages:
            avg_signals = total_signals / len(self.db.messages)
            print(f"平均每条消息信号数: {avg_signals:.2f}")
        
        print(f"{'='*60}\n")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="将 DBC 解码并导出为 JSON/TXT/CSV"
    )
    parser.add_argument(
        "dbc_file",
        help="DBC 文件路径"
    )
    parser.add_argument(
        "-o", "--out-dir",
        default=".",
        help="输出目录（默认当前目录）"
    )
    parser.add_argument(
        "-f", "--formats",
        nargs="+",
        choices=["json", "text", "csv"],
        default=["json", "text", "csv"],
        help="导出格式（可多选，默认 json text csv）"
    )
    parser.add_argument(
        "--indent",
        type=int,
        default=2,
        help="JSON 缩进空格数（默认 2）"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="打印 DBC 摘要信息"
    )
    return parser


def main(argv: List[str] | None = None):
    """命令行入口：解析参数并导出指定格式文件"""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    dbc_file = args.dbc_file
    try:
        print(f"正在加载 DBC 文件: {dbc_file}")
        decoder = DBCDecoder(dbc_file)

        if args.verbose:
            decoder.print_summary()

        out_dir = args.out_dir
        os.makedirs(out_dir, exist_ok=True)

        base_name = Path(dbc_file).stem + "_decoded"

        print("开始导出文件...\n")
        if "json" in args.formats:
            decoder.save_as_json(str(Path(out_dir) / f"{base_name}.json"), indent=args.indent)
        if "text" in args.formats:
            decoder.save_as_text(str(Path(out_dir) / f"{base_name}.txt"))
        if "csv" in args.formats:
            decoder.save_as_csv(str(Path(out_dir) / f"{base_name}.csv"))

        print("\n✓ 所有文件导出完成!")

    except FileNotFoundError:
        print(f"✗ 错误: 找不到文件 '{dbc_file}'")
        sys.exit(1)
    except Exception as e:
        print(f"✗ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
