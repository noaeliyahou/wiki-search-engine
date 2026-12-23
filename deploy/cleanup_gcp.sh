#!/bin/bash
# DESTRUCTIVE: deletes the VM, the firewall rule and the public IP.
# Run only after the testing period ends (Friday, January 8, 2027, 12:00).
INSTANCE_NAME="instance-1"
REGION=us-central1
ZONE=us-central1-c
PROJECT_NAME="YOUR_PROJECT_NAME_HERE"
IP_NAME="$PROJECT_NAME-ip"

gcloud compute instances delete -q $INSTANCE_NAME --zone $ZONE
# make sure there are no lingering instances
gcloud compute instances list
gcloud compute firewall-rules delete -q default-allow-http-8080
gcloud compute addresses delete -q $IP_NAME --region $REGION
