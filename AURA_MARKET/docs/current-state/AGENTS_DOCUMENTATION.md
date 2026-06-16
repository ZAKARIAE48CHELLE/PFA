# JADE Multi-Agent System (MAS) Documentation

This document describes the design, roles, message formats, performatives, and business rules of the four JADE agents running inside the AuraMarket environment.

---

## MAS Overview

The JADE platform runs inside the `agents-bridge` container (Spring Boot wrapper). When the bridge application boots, it initializes a local JADE container and deploys four agents:
1. **`AgentAcheteur`** (Buyer Assistant)
2. **`AgentNegociation`** (Automated Seller Agent)
3. **`AgentOffre`** (Pricing ML Ingestion Agent)
4. **`AgentSecurite`** (Security Audit & Fraud Detection Agent)

Communication is triggered synchronously via the REST Bridge controller using `JadeGateway.execute(...)` with `ACLMessage` packages.

```
       +---------------------------------------------+
       |             Agents REST Bridge              |
       +-------+------------+------------+-----------+
               |            |            |           |
    REQUEST    |            |            |           | REQUEST
    (JSON)     v            v            v           v (JSON)
       +-------+---+    +---+-------+    +---+-------+    +---+-------+
       |AgentOffre |    |  Agent    |    |  Agent    |    |Agent      |
       |           |    |Securite   |    |Acheteur   |    |Negociation|
       +-----+-----+    +-----+-----+    +-----+-----+    +-----+-----+
             |                |                |                |
             v                v                v                v
         POST /predict   POST /detect       Ollama LLM     Fuzzy Inference
         ML Service       ML Service     (auramarket-agent)   (.fcl file)
```

---

## Agent Details

### 1. AgentAcheteur (Buyer Agent)
* **Role**: Acts as the buyer's AI companion. Provides French chat interactions (using Ollama), suggests price proposals in manual mode, and implements negotiation loops.
* **Communication Performatives**:
  * **Receives**: `ACLMessage.REQUEST` containing a JSON payload with a `mode` parameter (`CHAT`, `NEGO_MANUEL`, or `NEGO_AUTO`).
  * **Replies**: `ACLMessage.INFORM` containing the generated text response or negotiation parameters.
* **Business Rules & prompt strategies**:
  * **CHAT**: Instructs the assistant to introduce itself as Aura, keep responses under 2-3 sentences, and explain MANUAL/AUTO negotiation.
  * **NEGO_MANUEL**: Instructs the assistant to evaluate the seller's counter-offer and suggest the next offer price without exceeding the buyer's budget.
  * **NEGO_AUTO**: Computes mathematical increment offers using `BuyerNegotiationStrategy.calculateNextOffer(...)`.
* **Current Limitations**:
  * **AUTO Loop Bypass**: The multi-round auto negotiation loop in `handleAutoNego` is bypassed by the REST Bridge's direct thread loop to prevent HTTP gateway timeouts. The agent's JADE container `handleAutoNego` method is unused in the active path.

---

### 2. AgentNegociation (Seller Agent)
* **Role**: Represents the seller during pricing negotiations. Computes counter-propositions using Fuzzy Logic, behavioral reinforcements, and stagnation protection.
* **Communication Performatives**:
  * **Receives**: `ACLMessage.PROPOSE` containing the current session price, proposed price, floor price, rounds, and history list.
  * **Replies**: `ACLMessage.INFORM` containing the updated price, concession rate, buyer behavior categorization, and trend.
* **Business Rules & fuzzy logic**:
  * **Fuzzy Engine**: Loads `/negotiation.fcl` inside the resource folder. Inputs: `ecart` (percentage distance between current price and buyer offer), `progression` (ratio of current round / max rounds), and `tendance` (offer progression direction). Output: `concessionRate`.
  * **Reinforcement system**: Evaluates the history of offers. If the buyer is increasing offers rapidly, the agent awards a bonus concession. If the buyer stagnates or proposes flat offers, the concession rate is penalized.
  * **Seller Resistance / Floor protection**: If the buyer proposes a price below `prixPlancher` ($P_{prop} < P_{floor}$), the agent enters resistance mode and limits concessions. It enforces a hard clamp preventing counter-propositions from ever violating the floor price ($P_{new} \ge P_{floor}$).
* **Current Limitations**:
  * The agent currently relies on the Fuzzy Logic configuration file and hardcoded mathematical formulas. An alternative path utilizing LLM inference (`runKimiSellerInference(...)`) exists in the code but is disabled to prevent GPU memory depletion.

---

### 3. AgentOffre (Pricing Recommendation Agent)
* **Role**: Consults the ML service to generate optimized promotional prices based on categorizations, base prices, and seller rankings.
* **Communication Performatives**:
  * **Receives**: `ACLMessage.REQUEST` containing product parameters.
  * **Replies**: `ACLMessage.INFORM` with predicted prices and discount rates, or `ACLMessage.FAILURE` if the ML service fails.
* **Business Rules**:
  * Resolves categorizations via `/classify/category` if the request lacks a category parameter.
  * Posts parameters to the ML service endpoint `/predict/price` to get the suggested discount percentage.
* **Current Limitations**:
  * Relies entirely on the availability of the external ML API (port `5000`). If the service crashes, the agent returns an error response, triggering audit failures.

---

### 4. AgentSecurite (Anti-Fraud and Content Security Agent)
* **Role**: Validates new promotional prices and text comments to prevent spam, pricing errors, or fraud.
* **Communication Performatives**:
  * **Receives**: `ACLMessage.REQUEST` containing a type selector (`OFFRE` or `COMMENTAIRE`).
  * **Replies**: `ACLMessage.INFORM` containing security verdicts (`SUSPECT` or `ACCEPTABLE`), trust scores, and price alternatives.
* **Business Rules**:
  * **OFFRE Validation**: Sends offer parameters to the ML API `/detect/offer` endpoint. If judged suspect, it parses alternative price suggestions.
  * **OFFRE Fallback**: If the ML API is offline, it applies static bounds checks:
    * Rejects prices $\le 0$.
    * Rejects offers $> 2\times$ base price.
    * Rejects offers $< 10\%$ of base price.
  * **COMMENTAIRE Validation**: Sends comment text and user ratings to the ML API `/detect/comment` or `/detect/fake-comment` endpoints.
* **Current Limitations**:
  * Fallbacks are static. If the ML service is offline, comments default to `AUTHENTIQUE` or throw a generic connection warning depending on the endpoint triggered.

---

## Questions / Uncertainties

* **Communication latency**: The blocking ACL message receive timeout is set to 300,000ms (5 minutes). Under high loads, blocked JADE behaviors might queue up, causing threads to lock.
* **Security Context Propagation**: JADE agents communicate using raw JSON messages. There is no cryptographic signing of message payloads between the REST bridge and the JADE container, exposing the agent system to injection if JADE ports are exposed publicly.

---

## Next AI Assistant Notes

* The JADE agent files are located in the [agents folder](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/agents/).
* Key methods to review:
  * `AgentNegociation.processNegotiation(...)` handles the seller's fuzzy inference, floor logic, and convergence: [AgentNegociation.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/agents/AgentNegociation.java#L108).
  * `AgentAcheteur.handleAutoNego(...)` represents the JADE buyer implementation: [AgentAcheteur.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/agents/AgentAcheteur.java#L127).
* The FCL configuration file is found in `agents/src/main/resources/negotiation.fcl`.
