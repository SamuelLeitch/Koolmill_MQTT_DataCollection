import paho.mqtt.client as mqtt
import ssl
from json import JSONDecoder, JSONEncoder
# import time

remote_broker = "a1muues3zhdsz1-ats.iot.us-east-1.amazonaws.com"
remote_port = 8883
keep_alive = 60

local_broker = "192.168.1.113"
local_port = 1883

ca_path = "AmazonRootCA1.pem"
cert_path = "certificate.pem.crt"
key_path = "private.pem.key"

def main():
    
    client = mqtt.Client(client_id="SHU_IOT_HUB", callback_api_version=mqtt.CallbackAPIVersion.VERSION2)

    dec = JSONDecoder()
    enc = JSONEncoder()
    path_acc = "test_acc.json"
    path_us = "test_us.json"
    data = []
    
    @client.connect_callback()
    def on_connect(client, userdata, connect_flags, reason_code, properties):

        print("Connected to mqtt broker")
        client.subscribe("balluff/data/iolink/devices/#")

    @client.message_callback()
    def on_message(client, userdata, message):

        payload = dec.decode(message.payload.decode("utf-8"))

        print(message.topic)
        print(payload['timestamp'])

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

    # client.on_connect = on_connect
    # client.on_message = on_message
    # client.on_connect_fail= on_connect_fail

    # client.tls_set(".\\AmazonRootCA1.pem", ".\\certificate.pem.crt", ".\\private.pem.key")
    # client.tls_set(ca_certs=ca_path,
            #    certfile=cert_path,
            #    keyfile=key_path,
            #    cert_reqs=ssl.CERT_REQUIRED,
            #    tls_version=ssl.PROTOCOL_TLSv1_2)
    # client.tls_insecure_set(True)
    client.username_pw_set("testing", "MaltBarley20")
    try:
        client.connect(local_broker, local_port)
    except Exception as e:
        print(e)

    client.loop_forever()


if __name__ == "__main__":
    main()