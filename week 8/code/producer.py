import csv
import json
import uuid
from confluent_kafka import Producer


def delivery_report(err, msg):
    if err is not None:
        print(f"Delivery failed: {err}")
    else:
        print(f"Message delivered to {msg.topic()} [{msg.partition()}]")


def main():
    conf = {
        'bootstrap.servers': '127.0.0.1:9092',
        'broker.address.family': 'v4'
    }

    producer = Producer(conf)
    csv_file_path = 'orders.csv'
    topic_name = 'orders'

    print(f"Streaming rows from {csv_file_path} to Kafka topic '{topic_name}'...")

    try:
        # Use utf-8-sig to safely handle hidden BOM characters in CSV files
        with open(csv_file_path, mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)

            for row in reader:
                # Clean header keys to strip whitespace and lowercase them
                cleaned_row = {k.strip().lower(): v for k, v in row.items() if k}

                order_record = {
                    "order_id": str(uuid.uuid4()),
                    "product_id": str(uuid.uuid4()),
                    "order_name": cleaned_row.get("order_name", "unknown"),
                    "item": cleaned_row.get("item", "unknown"),
                    "quantity": int(cleaned_row.get("quantity", 1))
                }

                value = json.dumps(order_record).encode("utf-8")

                producer.produce(
                    topic=topic_name,
                    value=value,
                    callback=delivery_report
                )
                producer.poll(0)

        producer.flush()
        print("Finished streaming all CSV rows successfully!")

    except FileNotFoundError:
        print(f"Error: Could not find '{csv_file_path}'. Please make sure it exists.")


if __name__ == "__main__":
    main()