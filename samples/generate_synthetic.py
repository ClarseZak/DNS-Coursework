import pandas as pd, numpy as np, random, os
os.makedirs("samples/out", exist_ok=True)

people = [
    {"Full Name":"Aisha Khan","Email":"aisha.khan@example.com","Tel":"07123456789","Post Code":"E1 6AN","Joined":"2023-05-17","DOB":"1999-08-03","NI_Number":"QQ123456C"},
    {"Full Name":"Jon Smyth","Email":"jon.smith@gmail.com","Tel":"7123456789","Post Code":"E16AN","Joined":"2022/12/01","DOB":"03/08/1999","NI_Number":"QQ123456C"},
    {"Full Name":"N/A","Email":"","Tel":"07123 000 000","Post Code":"","Joined":"2024-01-15","DOB":"","NI_Number":""}
]
pd.DataFrame(people).to_csv("samples/out/contacts_a.csv", index=False)

contacts_b = [
    {"first_name":"John","last_name":"Smith","email":"jon.smith@gmail.com","phone":"07123 456 789","postcode":"E1 6AN","created_at":"01-12-2022","date_of_birth":"1999-08-03","gdpr_opt_in":True},
    {"first_name":"AiSha","last_name":"Khan","email":"aisha.khan@example.com","phone":"+44 7123 456789","postcode":"E16 an","created_at":"2023-05-17","date_of_birth":"","gdpr_opt_in":True}
]
pd.DataFrame(contacts_b).to_csv("samples/out/contacts_b.csv", index=False)

events = [
    {"email":"aisha.khan@example.com","event_name":"Interview Skills","event_date":"2024-11-02","venue":"Room A","raw_row_id":"EV001"},
    {"email":"jon.smith@gmail.com","event_name":"CV Workshop","event_date":"2024-11-04","venue":"Room B","raw_row_id":"EV002"}
]
pd.DataFrame(events).to_csv("samples/out/events.csv", index=False)

payments = [
    {"payer_email":"jon.smith@gmail.com","amount_gbp":10.00,"payment_date":"2024-11-10","reference":"EVT-2211","notes":"card"},
    {"payer_email":"jon.smith@gmail.com","amount_gbp":10.00,"payment_date":"2024-11-10","reference":"EVT-2211","notes":"duplicate export?"}
]
pd.DataFrame(payments).to_csv("samples/out/payments.csv", index=False)

print("Synthetic CSVs written to samples/out/")
