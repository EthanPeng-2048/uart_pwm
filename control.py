import ch341
import threading

class SPIPWM_Fan:
    def __init__(self, dev, block_len=200, spi_speed=1):
        """
        block_len: PWM周期的字节数
        spi_speed: 0:20k, 1:100k, 2:400k, 3:800k Hz
        """
        self.dev = dev
        self.block_len = block_len
        self.spi_speed = spi_speed
        self.current_block = bytearray(block_len)
        self.running = False
        self.thread = None
        self._lock = threading.Lock()

        self.dev.spi_init(cs=ch341.SPI_NOCS)
        self.dev.set_spi_bit_order(ch341.SPI_MSBFIRST)
        self.dev._i2c_speed = self.spi_speed
        self.dev._update_config()

        bit_rates = [20000, 100000, 400000, 800000]
        spi_hz = bit_rates[self.spi_speed]
        total_bits = block_len * 8
        pwm_hz = spi_hz / total_bits
        print(f"SPI速度: {spi_hz/1000:.0f} kHz | 数据块: {block_len}字节={total_bits}位 | PWM频率: {pwm_hz:.1f} Hz")

    def set_duty(self, duty_ratio):
        duty = max(0.0, min(1.0, duty_ratio))
        total_bits = self.block_len * 8
        ones = int(round(total_bits * duty))
        ones = max(0, min(ones, total_bits))
        # 生成数据块
        full_bytes = ones // 8
        rem_bits = ones % 8
        block = bytearray(self.block_len)
        for i in range(full_bytes):
            block[i] = 0xFF
        if rem_bits and full_bytes < self.block_len:
            block[full_bytes] = (1 << rem_bits) - 1
        with self._lock:
            self.current_block = block

    def _send_loop(self):
        while self.running:
            with self._lock:
                block = self.current_block
            self.dev.spi_write(block)

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._send_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(0.5)
        self.dev.io_write(5, 0)

# 使用示例 - 设置频率为 1kHz (SPI 400kHz, block_len=50)
if __name__ == "__main__":
    with ch341.Ch341(0) as dev:
        fan = SPIPWM_Fan(dev, block_len=200, spi_speed=3)   # 400kHz SPI → 1kHz PWM
        fan.start()

        print("输入 0~100 设置占空比，q退出")
        while True:
            cmd = input("> ").strip()
            if cmd.lower() == 'q':
                break
            try:
                val = float(cmd)
                fan.set_duty(val / 100.0)
                print(f"占空比: {val}%")
            except:
                print("请输入0-100的数字")
        fan.stop()