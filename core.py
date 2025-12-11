import paho.mqtt.client as mqtt
import ssl
from json import JSONDecoder, JSONEncoder
import argparse
import sys
from datetime import datetime
# import time

remote_broker = "a1muues3zhdsz1-ats.iot.us-east-1.amazonaws.com"
remote_port = 8883
keep_alive = 60

# local_broker = "192.168.1.113"
local_port = 1883

ca_path = "AmazonRootCA1.pem"
cert_path = "certificate.pem.crt"
key_path = "private.pem.key"

def setup(local: bool) -> mqtt.Client:

    client = mqtt.Client(client_id="SHU_IOT_HUB", callback_api_version=mqtt.CallbackAPIVersion.VERSION2)

    if local:
        client.username_pw_set("testing", "MaltBarley20")
        # pass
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

def main(local, local_ip):

    now = datetime.now()
    date = now.strftime("%Y%m%d_%H_%M_%S")

    dec = JSONDecoder()
    enc = JSONEncoder()
    path_acc = f"data_acc_{date}.json"
    path_us = f"data_us_{date}.json"
    data = []

    client = setup(local)
    
    @client.connect_callback()
    def on_connect(client, userdata, connect_flags, reason_code, properties):

        print("Connected to mqtt broker")
        if local:
            client.subscribe("balluff/data/iolink/devices/#")
        else:
            client.subscribe("/sensor/metrics")

    @client.message_callback()
    def on_message(client, userdata, message):

        payload = dec.decode(message.payload.decode("utf-8"))

        print(message.topic)
        print(payload['timestamp'])

        if local:
            if "databytes" in message.topic:
                to_write = {'timestamp': payload['timestamp'], 'data': payload['data']['bytes']}
                if "master1port1" in message.topic:
                    with open(path_acc, "a") as f:
                        f.write(enc.encode(to_write).strip())
                        f.write("\n")
                elif "master1port8" in message.topic:
                    with open(path_us, "a") as f:
                        f.write(enc.encode(to_write).strip())
                        f.write("\n")

    @client.connect_fail_callback()
    def on_connect_fail(client, userdata):
        print(f"{client} failed to connect to MQTT broker")

    try:
        if local:
            client.connect(local_ip, local_port)
        else:
            client.connect(remote_broker, remote_port)
    except Exception as e:
        print(e)

    client.loop_forever()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument('--local', action="store_true", dest='local', default=False)
    parser.add_argument('--address', action="store", dest="local_ip", default=None)

    args = parser.parse_args()

    if args.local and args.local_ip == None:
        # print()
        sys.exit("Error: if using local broker, you MUST provide the IP address with --address")

    main(args.local, args.local_ip)