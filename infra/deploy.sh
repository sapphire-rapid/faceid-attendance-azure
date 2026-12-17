#!/usr/bin/env bash
# First deploy of the FaceID API to Azure Container Apps.
# Run in Azure Cloud Shell (portal.azure.com -> >_ icon -> Bash). Takes ~5 minutes.
set -euo pipefail

RG=rg-faceid            # resource group: the folder that holds everything
LOC=${LOC:-eastasia}    # Azure for Students (Amrita) allows only a few regions; East Asia is one that also offers Container Apps
ENV=faceid-env          # Container Apps environment (shared network + logs)
APP=faceid-api          # the app itself
IMAGE=ghcr.io/sapphire-rapid/faceid-attendance-azure:latest

az extension add --name containerapp --upgrade --only-show-errors
az provider register --namespace Microsoft.App --wait
az provider register --namespace Microsoft.OperationalInsights --wait

az group create -n $RG -l $LOC -o none
az containerapp env create -n $ENV -g $RG -l $LOC -o none

az containerapp create -n $APP -g $RG --environment $ENV \
  --image $IMAGE --target-port 8000 --ingress external \
  --cpu 1.0 --memory 2.0Gi \
  --min-replicas 0 --max-replicas 1 \
  -o none

FQDN=$(az containerapp show -n $APP -g $RG --query properties.configuration.ingress.fqdn -o tsv)
echo
echo "Deployed: https://$FQDN"
echo "First request after idle takes ~30-60 s (cold start: the app scales to zero when unused)."
echo "Try:  curl https://$FQDN/health"
