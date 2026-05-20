import serial
import threading
import time

class UART_PWM_10bit:
    def __init__(self, port, baudrate=115200, block_len=100):
        """
        block_len: 每个数据块包含的字节数（越大分辨率越高，但响应速度略慢）
        """
        self.port = port
        self.baudrate = baudrate
        self.block_len = block_len
        self.ser = None
        self.current_block = bytearray(block_len)  # 初始全0
        self.running = False
        self.thread = None
        
        # 固定开销：每字节有1个起始位(低) + 1个停止位(高)
        self.total_bits = block_len * 10          # 总位数
        self.fixed_high_bits = block_len          # 停止位个数 = block_len
        
    def open(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=0)
            print(f"CH340 已打开 {self.port} @ {self.baudrate} bps")
            return True
        except Exception as e:
            print(f"打开失败: {e}")
            return False
    
    def set_duty_10bit(self, value):
        """
        value: 0 ~ 1023，对应占空比 0% ~ 100%
        实际输出占空比范围会被限制在 10% ~ 90% 之间，因为起始位和停止位固定。
        """
        # 将 0~1023 映射到 0~1
        target_duty = value / 1023.0
        # 实际可实现占空比范围 [10%, 90%]
        # 将目标映射到 [0.1, 0.9]
        mapped_duty = 0.1 + target_duty * 0.8
        # 计算所需的高电平总位数
        required_high_bits = int(round(mapped_duty * self.total_bits))
        # 固定高电平位数 = 停止位个数
        fixed_high = self.fixed_high_bits
        # 需要在数据位中置1的个数
        ones_in_data = required_high_bits - fixed_high
        ones_in_data = max(0, min(ones_in_data, self.block_len * 8))
        
        # 生成数据块：前 ones_in_data 个数据位设为1，其余为0
        # 注意：数据位在每个字节中是从 LSB 到 MSB，但顺序不影响平均电平
        # 为简单，将整个字节数组的前 floor(ones_in_data/8) 个字节全设为 0xFF，
        # 最后一个字节部分位为1
        full_bytes = ones_in_data // 8
        remaining_bits = ones_in_data % 8
        
        block = bytearray(self.block_len)
        for i in range(full_bytes):
            block[i] = 0xFF
        if remaining_bits > 0 and full_bytes < self.block_len:
            block[full_bytes] = (1 << remaining_bits) - 1
        
        self.current_block = block
        
        actual_high_bits = fixed_high + ones_in_data
        actual_duty = actual_high_bits / self.total_bits * 100
        print(f"设置占空比: 请求 {value}/1023 ({target_duty*100:.1f}%) -> 实际 {actual_duty:.1f}% (数据块中1的个数={ones_in_data})")
    
    def _send_loop(self):
        """连续循环发送当前数据块"""
        while self.running and self.ser and self.ser.is_open:
            self.ser.write(self.current_block)
            # 不加延时，全速发送
    
    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._send_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=0.5)
        if self.ser:
            self.ser.close()

# 使用示例
def main():
    pwm = UART_PWM_10bit(port='COM5', baudrate=128000, block_len=200)  # Windows 示例，Linux 用 /dev/ttyUSB0
    if not pwm.open():
        return
    pwm.start()
    
    print("输入 0~1023 设置占空比，q 退出")
    try:
        while True:
            cmd = input("> ").strip()
            if cmd.lower() == 'q':
                break
            try:
                val = int(cmd)
                val = max(0, min(1023, val))
                pwm.set_duty_10bit(val)
            except:
                print("请输入整数 0-1023")
    except KeyboardInterrupt:
        pass
    finally:
        pwm.stop()
        print("退出")

if __name__ == "__main__":
    main()
