# Azure DevOps Variable Groups Setup

## Group 1: banking-app-variables (non-secret)

Create in Azure DevOps → Pipelines → Library → Variable groups

| Variable Name        | Value (example)                         | Secret? |
|----------------------|-----------------------------------------|---------|
| ACR_LOGIN_SERVER     | acrbanking<suffix>.azurecr.io           | No      |
| AKS_CLUSTER_NAME     | aks-banking-prod                        | No      |
| AKS_RESOURCE_GROUP   | rg-banking-prod                         | No      |
| K8S_NAMESPACE        | banking                                 | No      |

## Group 2: banking-app-secrets (sensitive)

| Variable Name             | Value                    | Secret? |
|---------------------------|--------------------------|---------|
| ACR_SERVICE_CONNECTION    | acr-banking-prod         | Yes     |
| AKS_SERVICE_CONNECTION    | aks-banking-prod         | Yes     |

## Required Azure DevOps Service Connections

1. **ACR Docker Registry Service Connection**
   - Type: Docker Registry
   - Name: acr-banking-prod
   - Registry: <ACR_LOGIN_SERVER>
   - Auth: Service Principal or Managed Identity

2. **AKS Kubernetes Service Connection**
   - Type: Kubernetes
   - Name: aks-banking-prod
   - Auth: Azure Subscription + AKS Cluster

3. **Azure Resource Manager Connection** (for Terraform pipeline)
   - Type: Azure Resource Manager
   - Scope: Subscription
   - Auth: Service Principal
