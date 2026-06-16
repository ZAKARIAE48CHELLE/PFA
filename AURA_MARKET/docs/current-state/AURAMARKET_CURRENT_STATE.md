# AuraMarket Current State Architecture

This document outlines the architecture, microservices layout, frontend structure, database integration, and JADE Multi-Agent System (MAS) configuration of AuraMarket.

---

## Architecture Overview

AuraMarket is a microservice-based smart marketplace with:
* An **Angular 17+** Single Page Application (SPA) frontend.
* A **Spring Cloud Gateway** acting as the API Gateway.
* Four Spring Boot microservices backed by **PostgreSQL** databases.
* A JADE Agents Bridge service running a local JADE platform container with four JADE agents and LLM support.
* An external Python Machine Learning API providing price predictions and anti-fraud detection.

### System Diagram

```
+-------------------------------------------------------------------+
|                       Angular 17+ Frontend                        |
+---------------------------------+---------------------------------+
                                  | HTTP / WebSockets (STOMP)
                                  v
+-------------------------------------------------------------------+
|                    API Gateway (Port 8080)                        |
+------------------------+--------+--------+--------+---------------+
                         |        |        |        |
    +--------------------+        |        |        +--------------------+
    | /auth/**                    |        | /negotiations/**            | /agent/**
    v                             |        v                             v
+-----------------------+         |      +-----------------------+     +-----------------------+
|  Auth Service (8081)  |         |      | Negotiation Srv (8803)|     |  Agents Bridge (8085) |
|  DB: auramarket_auth  |         |      | DB: auramarket_nego   |     |  JADE Main Container  |
+-----------------------+         |      +-----------------------+     +-----------+-----------+
                                  | /products/**                                   |
                                  v /offers/**                                     | ACL Messages
                        +-----------------------+                                  v
                        | Product Service (8082)|                     +----------------------------+
                        | DB: auramarket_product|                     | JADE Agents:               |
                        +-----------------------+                     | - AgentAcheteur (Kimi LLM) |
                                  |                                   | - AgentNegociation (Fuzzy) |
                                  v /audits/**                        | - AgentOffre (ML predict)  |
                        +-----------------------+                     | - AgentSecurite (ML fraud) |
                        |  Audit Service (8084) |                     +------------+---------------+
                        | DB: auramarket_audit  |                                  |
                        +-----------------------+                                  | HTTP API
                                                                                   v
                                                                      +----------------------------+
                                                                      | Python ML Service (5000)   |
                                                                      +----------------------------+
```

---

## Core Infrastructure Components

### 1. Angular Frontend
* **Path**: `frontend/`
* **Technologies**: Angular (standalone components architecture), SockJS, StompJS, ngx-pagination, Chart.js.
* **Role**: Renders product search, listing, detail page, checkout, and dashboards for Buyers (dashboard-acheteur), Sellers (seller-dashboard), and Supervisors (supervisor-dashboard & errors-dashboard). Communicates with the gateway using JSON HTTP APIs and WebSockets.

### 2. API Gateway
* **Path**: `microservices/api-gateway/`
* **Port**: `8080`
* **Technologies**: Spring Cloud Gateway, Reactive Web.
* **Routing Table**:
  * `/auth/**` -> `http://auth-service:8081`
  * `/products/**`, `/offers/**`, `/commandes/**` -> `http://product-service:8082`
  * `/negotiations/**` -> `http://negotiation-service:8083`
  * `/audits/**` -> `http://audit-service:8084`
  * `/ws/**` -> `http://audit-service:8084` (real-time error events)
  * `/ws-negotiation/**` -> `http://negotiation-service:8083` (real-time chat events)
  * `/agent/**` -> `http://agents-bridge:8085` (response timeout set to 5 minutes to accommodate LLM reasoning latency).

### 3. Microservices

#### A. Auth Service
* **Port**: `8081`
* **Database**: `auramarket_auth`
* **Role**: Handles user registrations, hash authentication, JWT validation, and supervisor-level CRUD operations on users.

#### B. Product Service
* **Port**: `8082`
* **Database**: `auramarket_product`
* **Role**: Manages the product catalog, active promotions (offers), orders, and checkout. Communicates with the Audit Service to record audit events.

#### C. Negotiation Service
* **Port**: `8083`
* **Database**: `auramarket_negotiation`
* **Role**: Manages manual and automatic negotiation sessions. Emits WebSocket updates on negotiation chats via `/topic/negotiation/{id}` and user alerts via `/topic/user/{userId}/notifications`.

#### D. Audit Service
* **Port**: `8084`
* **Database**: `auramarket_audit`
* **Role**: Stores standard auditing logs (`audits` table) and system error reports (`system_errors` table). Emits WebSocket events via `/topic/errors`.

### 4. JADE Agents Bridge
* **Path**: `agents/`
* **Port**: `8085` (REST API), `1099` (JADE Platform Main Host)
* **Technologies**: Spring Boot Web, JADE platform framework.
* **Role**: Exposes JADE agents as synchronous REST APIs. Instantiates the JADE Runtime, boots a Main Container, registers local agents, and bridges external REST requests into JADE ACL (Agent Communication Language) transactions. Integrates with Ollama for local LLM inference.

---

## Database Schema Partitioning

AuraMarket uses **PostgreSQL** running on port `5433` (configured in docker-compose) with four isolated databases. 

1. **`auramarket_auth`**: Contains `utilisateurs`, `acheteurs` (inherits `utilisateurs` with JOINED strategy), and `vendeurs` (inherits `utilisateurs` with JOINED strategy).
2. **`auramarket_product`**: Contains `produits`, `commentaires`, and `offres` tables.
3. **`auramarket_negotiation`**: Contains `negociations` and `messages_negociation` tables.
4. **`auramarket_audit`**: Contains `audits` and `system_errors` tables.

*Note: Since database schemas are separated, relationships (such as foreign keys referencing product IDs or user IDs) are validated and enforced logically at the service level, not via DB-level constraints.*

---

## Inter-Service Communication

1. **REST Gateway Proxy**: The Angular frontend sends all requests to port `8080`. The Gateway proxies them using path predicates.
2. **Spring RestTemplate**: Services query adjacent services synchronously. For example:
   * The `Agents Bridge` queries `Product Service` via `http://product-service:8082/products/{id}` to fetch actual price information during a negotiation.
   * `Product Service` forwards errors to `Audit Service` via `/audits/errors`.
3. **WebSocket Pub/Sub**:
   * StompJS client on the frontend connects to `/ws-negotiation/` (Negotiation Service).
   * StompJS client on the supervisor dashboard connects to `/ws/` (Audit Service) to capture real-time system errors and play sound alerts.

---

## Questions / Uncertainties

* **Cross-DB Transactions**: Currently, there is no transactional manager (like Saga or 2PC) for cross-service database operations (e.g., product stock deduction on order creation). Inconsistencies may arise if a payment confirms but stock update fails.
* **Service Discovery**: The docker-compose relies on static DNS alias names (e.g., `http://product-service:8082`). No active Eureka or Consul registry is configured.

---

## Next AI Assistant Notes

* To inspect routing, check the gateway config: [application.yml](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/api-gateway/src/main/resources/application.yml).
* To see how microservices boot, look at [docker-compose.yml](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/docker-compose.yml).
* Ensure that the local machine running the application has Ollama up and model `auramarket-agent` loaded on `11434` before attempting negotiation or chatbot interactions.
