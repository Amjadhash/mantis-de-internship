import json
from confluent_kafka import Consumer, KafkaError


def main():
    # Consumer configuration pointing to your local broker
    conf = {
        'bootstrap.servers': '127.0.0.1:9092',
        'group.id': 'streamstore-consumer-group',
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': True,
        'broker.address.family': 'v4'
    }

    consumer = Consumer(conf)
    topic_name = 'orders'

    # Subscribe to the Kafka topic
    consumer.subscribe([topic_name])

    print(f"Listening for messages on Kafka topic '{topic_name}'... (Press Ctrl+C to exit)")

    try:
        while True:
            # Poll for messages with a 1-second timeout
            msg = consumer.poll(1.0)

            if msg is None:
                continue
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                else:
                    print(f"Consumer error: {msg.error()}")
                    break

            # Decode the JSON message payload
            record_value = json.loads(msg.value().decode('utf-8'))

            print(f"Received Order -> Partition: {msg.partition()} | Offset: {msg.offset()} | Data: {record_value}")

    except KeyboardInterrupt:
        print("\nStopping consumer gracefully...")
    finally:
        consumer.close()


if __name__ == "__main__":
    main()