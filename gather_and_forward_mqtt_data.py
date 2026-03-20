import paho.mqtt.client as mqtt
import ssl
from json import JSONDecoder, JSONEncoder, dumps
import argparse
import sys
from datetime import datetime, timezone
import time
import math
import numpy as np

remote_broker = "a1muues3zhdsz1-ats.iot.us-east-1.amazonaws.com"
remote_port = 8883
keep_alive = 60

# local_broker = "192.168.1.113"
local_port = 1883

ca_path = "../certs/AmazonRootCA1.pem"
cert_path = "../certs/certificate.pem.crt"
key_path = "../certs/private.pem.key"

# TODO:: helpers file!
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


def setup(local: bool) -> mqtt.Client:

    client = mqtt.Client(client_id="SHU_IOT_HUB", callback_api_version=mqtt.CallbackAPIVersion.VERSION2)

    if local:
        client.username_pw_set("testing", "MaltBarley20")
    else:
        # client.on_connect = on_connect
        # client.on_message = on_message
        # client.on_connect_fail= on_connect_fail
    # 
        # client.tls_set(".\\AmazonRootCA1.pem", ".\\certificate.pem.crt", ".\\private.pem.key")
        client.tls_set(ca_certs=ca_path,
                certfile=cert_path,
                keyfile=key_path,
                cert_reqs=ssl.CERT_REQUIRED,
                tls_version=ssl.PROTOCOL_TLSv1_2)
        client.tls_insecure_set(True)

    return client

def main(forward):
    local = True    
    local_ip = "127.0.0.1"
    now = datetime.now()
    date = now.strftime("%Y%m%d_%H_%M_%S")

    dec = JSONDecoder()
    enc = JSONEncoder()
    path_acc = f"data_acc_{date}.json"
    path_us = f"data_us_{date}.json"
    data = []

    timer = 0
    timer_limit = 1

    global last_time 
    last_time = 0

    local_client = setup(True)
    remote_client = setup(False)

    # local_client = mqtt.Client(client_id="test1", callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    # remote_client = mqtt.Client(client_id="test2", callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    
    @local_client.connect_callback()
    def on_connect(client, userdata, connect_flags, reason_code, properties):

        print("Connected to mqtt broker")
        if local:
            client.subscribe("balluff/data/iolink/devices/#")
        else:
            client.subscribe("/sensor/metrics")

    @local_client.message_callback()
    def on_message(client, userdata, message):

        global last_time

        payload = dec.decode(message.payload.decode("utf-8"))

        print(message.topic)
        print(payload['timestamp'])


        # Need to ask which port the vibration sensor is plugged into
        if local:   
            if "databytes" in message.topic:
            # if True:
                #to_write = {'timestamp': payload['timestamp'], 'data': payload['data']['bytes']}
                to_write = {'timestamp': int(datetime.now(timezone.utc).timestamp()), 'data': payload['data']['bytes']}
                #to_write = {'timestamp': payload['timestamp'], 'data': payload['data']}
                if "master1port1" in message.topic:
                    with open(path_acc, "a") as f:
                        f.write(enc.encode(to_write).strip())
                        f.write("\n")
                elif "master1port8" in message.topic:
                    with open(path_us, "a") as f:
                        f.write(enc.encode(to_write).strip())
                        f.write("\n")

                curr_time = time.time()
                print(curr_time - last_time)

                if (curr_time - last_time) >= 1 and forward:

                    b = np.array(to_write['data'])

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
                    
                    to_publish = {"x": x_val, "y": y_val, "z": z_val}

                    remote_client.publish("/topic/vibration/IND_WAN_MAI_F1_02/tags", dumps(to_publish))

                    last_time = time.time()

    @local_client.connect_fail_callback()
    def on_connect_fail(client, userdata):
        print(f"{client} failed to connect to MQTT broker")

    try:
        local_client.connect(local_ip, local_port)
            # local_client.connect("127.0.0.1", "1883")
        if forward:
            remote_client.connect(remote_broker, remote_port)
    except Exception as e:
        print(e)

    local_client.loop_start()
    if forward:
        remote_client.loop_start()

    input("Press Enter to Halt!\n")

    local_client.disconnect()
    if forward:
        remote_client.disconnect()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    # parser.add_argument('--local', action="store_true", dest='local', default=False)
    # parser.add_argument('--address', action="store", dest="local_ip", default=None)
    parser.add_argument('--forward', action='store_true', dest='forward', default = False)

    args = parser.parse_args()

    # if args.local and args.local_ip == None:
        # print()
        # sys.exit("Error: if using local broker, you MUST provide the IP address with --address")

    main(args.forward)
