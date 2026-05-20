import pych341

# 1. 连接设备
device = pych341.CH341()
device.open()

# 2. 初始化SPI，设置速率（例如1MHz）和模式
device.init_spi(clock_hz=1000000, mode=0)

# 3. 发送数据以控制PWM。例如，连续发送同一个字节。
# 这里假设SPI的MOSI引脚直接连接到风扇的PWM信号线上。
while True:
    device.spi_write([0x80]) # 发送0x80，约50%的占空比效果

# 4. 关闭设备
device.close()