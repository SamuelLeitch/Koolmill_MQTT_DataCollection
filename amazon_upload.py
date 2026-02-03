import core
from json import JSONDecoder, dumps
import math
import numpy as np
import time
from collections import deque

def b2f(b: bytes) -> float:

    sgn = math.pow(-1, (b[0] & 128) >> 7)
    exp = ((b[0] & 127) << 1) + ((b[1] & 128) >> 7)

    exponent = math.pow(2, exp-127)

    mant = ((b[1] & 127) << 15) + (b[2] << 6) + b[3]

    fraction = 1

    for i in range(1, 23):

        # print(fraction)
        # print((mant & 1 << (23 - i)) * math.pow(2, -i))
        # print(f"23-i = {23-i}")
        # print(f"2^-i = {math.pow(2, -i)}")
        fraction += ((mant & 1 << (23 - i)) >> (23-i)) * math.pow(2, -i)

    return sgn*exponent*fraction

def get_data(file):

    with open(file, "r") as f:

        raw = f.readlines()

    dec = JSONDecoder()

    return [dec.decode(r) for r in raw]

def simulate(file, client, threshold=2.5, connect=False):
    # simulate the collection of data using data in file
    # if connect = True then actually connect to amazon and upload data
    # if False then don't and just print to console

    data = get_data(file)

    @client.connect_callback()
    def on_connect(client, userdata, connect_flags, reason_code, properties):
        print("Connected to MQTT broker")

    if connect:
        client.connect(core.remote_broker, core.remote_port)
        # client.connect("localhost", 1883)

    run = True
    idx = 0
    last_ten = deque([])       # assuming 0.1s data rate this will be 1 seconds worth of data

    runtime = 0

    while run == True:

        b = np.array(data[idx]['data'])

        b_1 = b[:4]
        b_1 = int((b_1[0] << 24) + (b_1[1] << 16) + (b_1[2] << 8) + b_1[3]).to_bytes(4, byteorder='big')
        # print(b2f(b_1))

        b_2 = b[4:8]
        b_2 = int((b_2[0] << 24) + (b_2[1] << 16) + (b_2[2] << 8) + b_2[3]).to_bytes(4, byteorder='big')
        # print(b2f(b_2))

        b_3 = b[8:12]
        b_3 = int((b_3[0] << 24) + (b_3[1] << 16) + (b_3[2] << 8) + b_3[3]).to_bytes(4, byteorder='big')
        # print(b2f(b_3))

        x_val = b2f(b_1)
        y_val = b2f(b_2)
        z_val = b2f(b_3)

        mag = math.sqrt((x_val*x_val)+(y_val*y_val)+(z_val*z_val))

        last_ten.append(mag)

        if len(last_ten) > 10:
            last_ten.popleft()


        idx += 1

        time.sleep(0.1)

        runtime += 0.1

        if runtime >= 1:

            critical: bool = False
            warning: bool = False
            normal: bool = False
            
            avg = np.mean(last_ten)

            num_over = int(np.sum([1 if x > threshold else 0 for x in last_ten]))

            if avg >= threshold and num_over > 3:
                #Should this be the critical warning?
                critical = True
            elif num_over > 8:
                critical = True
            elif num_over > 5:
                warning = True
            else:
                # critical = False
                # warning = False
                normal = True

            packet = {
                "num_over" : num_over,
                "avg": avg,
                "critical": critical,
                "warning": warning,
                "normal": normal
            }

            print(dumps(packet))
            # print(dumps(data[idx]))

            if connect:
                client.publish("/topic/vibration/IND_WAN_F1_02/tags", dumps(packet))
                # client.publish("balluff/data/iolink/devices/", dumps(data[idx]), )

            runtime = 0
        
        if idx >= len(data) - 10:
            run = False

            



# For now, get it working with the dummy data
def main():

    # file = "data_acc_20250829_14_43_20.json"    # TODO:: make me a command arg
    file = "data_acc_20250903_16_06_24.json"

    client = core.mqtt.Client()


    connect = False     # TODO:: make me a command arg

    threshold = 2.5 # TODO:: make me a command arg

    simulate(file, client, threshold, connect)


if __name__ == "__main__":
    main()