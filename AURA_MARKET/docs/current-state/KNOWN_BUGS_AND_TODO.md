# Known Bugs, Security Risks, and TODOs

This document records active bugs, missing input validations, potential security risks, performance bottlenecks, and recommended next steps for development.

---

## Active Bugs

### 1. JADE Buyer Agent AUTO Loop Bypassed (BUG / PARTIAL)
* **Description**: The multi-round auto negotiation loop in `AgentAcheteur.java` (using JADE behaviors) is bypassed. Instead, the Agents REST Bridge (`AgentRestBridge.java`) executes a direct loop using Java local threads, contacting the seller agent (`AgentNegociation`) directly.
* **Impact**: JADE is used as a wrapper rather than a true multi-agent runtime. Buyer-side JADE behaviors are bypassed.
* **File Location**: [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java#L929).

### 2. State Loss on Agents Bridge Restart (BUG / RISK)
* **Description**: The Agents Bridge holds active manual and automatic negotiation states in memory-only maps (`manualStateMap` and `autoStateMap`).
* **Impact**: If the `agents-bridge` container restarts during an active multi-round negotiation, the current round counters and offer lists are wiped out. The client will be forced to restart from round 1, ignoring previous concessions.

### 3. Missing Expiry Date Sync for Active Promotions (BUG / TODO)
* **Description**: When a promotional offer (`Offre`) expires (end date < now), the frontend invalidates it dynamically. However, the database's `produits.prix_offre` field is not cleared on the backend, meaning adjacent service API calls might still receive the stale promotion price.

---

## Suspicious Behavior & Missing Validations

### 1. Inconsistent ID Validation across Services (TODO)
* **Description**: The microservices run on independent databases. If a user deletes a product or a user account, related references in the `negociations` or `messages_negociation` tables are not cascade-deleted, resulting in orphaned UUIDs and potential UI crashes when fetching product references.

### 2. Lack of Transaction Rollbacks (TODO)
* **Description**: In the Product Service, when checkout is completed, the order is created. However, there is no transactional safeguard (Saga pattern or 2PC) to rollback the transaction if subsequent stock deduction or payment processing fails.

---

## Security Problems

### 1. Unsecured Internal Microservice Ports (SECURITY / RISK)
* **Description**: Internal microservice ports (`8081`, `8082`, `8083`, `8084`, `8085`) are exposed in `docker-compose.yml` to the host machine.
* **Impact**: External clients can bypass the Gateway (`8080`) and hit microservices directly without JWT validation.
* **Remediation**: Remove external port exposure mappings (e.g. change `"8081:8081"` to internal port declarations only) and restrict direct access to network alias domains.

### 2. JADE ACL Payloads lack Signature Verification (SECURITY / RISK)
* **Description**: The JADE platform container executes ACL propositions based on raw JSON inputs from the REST Bridge. If an attacker gains access to the JADE port `1099`, they can inject arbitrary proposals bypass Spring Security contexts entirely.

---

## Performance Bottlenecks

### 1. Local LLM Latency (PERFORMANCE)
* **Description**: Ollama runs on `host.docker.internal:11434`. Standard local LLM inference can take 2 to 12 seconds per call depending on GPU capabilities.
* **Impact**: If multiple users query the chatbot or negotiate manually at the same time, the bridge threads may block, leading to gateway timeouts.

---

## Recommended Next Fixes

1. **Implement State Recovery on Agents Bridge**:
   Modify `AgentRestBridge` to reconstruct the negotiation state maps from the `messages_negociation` table history in the database if an active session ID is missing from memory.
2. **Setup Spring Cloud Eureka Discovery**:
   Implement dynamic service registration to eliminate static Docker DNS dependencies.
3. **Add Database Cascades**:
   Add database event listener hooks to delete orphaned negotiation chat logs when a product is deleted.
4. **Close Service Ports**:
   Close public access to port `8081`-`8085` in `docker-compose.yml` so only gateway port `8080` is exposed.

---

## Questions / Uncertainties

* **Database Schema Synchronization**: Using Spring `hibernate.ddl-auto=update` is active. This can cause synchronization mismatches if schema updates fail silently on startup.
* **User Block / Restriction**: If a user is blocked (`BLOQUE`), they can still log in because the auth-service login process does not verify the user status.

---

## Next AI Assistant Notes

* Review [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java) to verify the map structures.
* Check [docker-compose.yml](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/docker-compose.yml) to see which ports are exposed.
