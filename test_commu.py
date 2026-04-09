import serial, time

ser = serial.Serial(port="COM3", baudrate=115200)

msg = b'test\n'
ser.write(msg)
print("Sent:", msg.decode().strip())

while (1):
    data = ser.read(256)  
    print(data)