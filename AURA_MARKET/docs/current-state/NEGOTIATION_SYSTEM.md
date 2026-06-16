# Negotiation System Mechanics

This document explains the technical implementation of the manual and automatic negotiation systems, WebSockets event streams, state storage, and price convergence rules.

---

## Negotiation Modes

AuraMarket supports two modes of negotiation: **MANUAL** and **AUTO**. These are selected by the buyer on the negotiation dashboard tab and updated via a PATCH request to the backend.

### 1. MANUAL Mode
* **Flow**: A real-time chat conversation between the human buyer and either a human seller (interactive dashboard) or the automated JADE Seller Agent (`AgentNegociation`).
* **JADE Interaction**: Every time the buyer proposes a price in MANUAL mode, the request is routed through the Agents Bridge. The bridge creates an `ACLMessage` with performative `PROPOSE` and contacts `AgentNegociation`.
* **Fuzzy Logic Seller**: `AgentNegociation` processes the offer through a fuzzy logic system (`negotiation.fcl`) and responds with a counter-offer, which is saved in the message log and pushed to the client.
* **AI Copilot Suggestions**: The buyer can click "Demander suggestion IA". This makes a call to the JADE `AgentAcheteur` which queries Ollama (`KimiService`) with `SystemPrompts.negoComment(...)` to suggest the next best price to type.

### 2. AUTO Mode
* **Flow**: The buyer sets a target budget (maximum acceptable price) and triggers the auto negotiation. The Agents Bridge runs the entire negotiation loop autonomously over multiple rounds and logs the final result.
* **Bypass optimization (PARTIAL)**: To prevent HTTP gateway timeouts, the Agents Bridge executes the loop within a single REST transaction (`/agent/nego/auto/start`) by directly calling the mathematical buyer strategy (`BuyerNegotiationStrategy.calculateNextOffer(...)`) and communicating with `AgentNegociation` (the JADE seller agent) round-by-round.
* **Frontend Animation**: When the frontend receives the list of rounds from the REST response, it uses timed offsets (`setTimeout`) to append messages sequentially to the chat history:
  * Round $i$: `AGENT_ACHETEUR` proposes $P_{buy}$ (800ms * i delay)
  * Round $i$: `AGENT_VENDEUR` proposes $P_{sell}$ (800ms * i + 400ms delay)
  * After all rounds: `SYSTEM` prints final result (success/fail).

---

## Negotiation Telemetry and Sender Types

Every message logged in the database has a designated `sender` field which determines the message bubble layout on the Angular dashboard:
* **`ACHETEUR`**: Human buyer manually proposing a price.
* **`VENDEUR`**: Human seller manually proposing a price or initial greeting.
* **`AGENT_ACHETEUR`**: AI Agent representing the buyer in AUTO mode.
* **`AGENT_VENDEUR`**: AI Agent representing the seller in AUTO mode.
* **`SYSTEM`**: System notification messages (e.g. "La négociation a commencé", "Accord trouvé !", "Budget invalide").

---

## Status Lifecycle

Negotiations contain a state/status field in the database:
* **`OPEN`**: Active negotiation.
* **`ACCEPTED`**: The seller accepted the buyer's offer (either manually or via convergence).
* **`CLOSED`**: The session closed without agreement (e.g., after 3 invalid budget attempts).

---

## Budget Limits & The "3-Strikes" Rule

* **Minimum Acceptable Price (`prixPlancher` / `prixMin`)**: The seller defines a secret floor price.
* **Invalid Budget Detection**: 
  * If the buyer's proposed price or target budget is lower than `prixPlancher` (`target < prixPlancher`), it is considered invalid.
  * In AUTO mode, starting a negotiation with an invalid budget immediately fails. The system inserts a message: `"Votre budget de {X} MAD est inférieur au prix minimum acceptable. La négociation automatique ne peut pas aboutir."`
* **The "3-Strikes" Auto-Close**: 
  * The frontend tracks how many times an invalid budget notification message has been generated.
  * If the number of system warning messages regarding budget limits reaches 3, the frontend calls the Negotiation Service `/close` endpoint.
  * The negotiation status is updated to `CLOSED` and a system closing message is persisted: `"La négociation a été fermée après 3 budgets invalides."`

---

## Double-Click Protection / Concurrency

* **`autoInProgress` Guard**: 
  * The bridge memory map holds `AutoNegotiationState` for each negotiation ID.
  * When a request starts, it sets `state.autoInProgress = true`.
  * If the user double-clicks the "Lancer négociation automatique" button, the second request hitting `/agent/nego/auto/start` catches the guard:
    ```java
    if (state.autoInProgress) {
        return ResponseEntity.ok(Map.of("mode", "AUTO", "status", "ERROR", "message", "Une négociation automatique est déjà en cours."));
    }
    ```
  * Once the loop concludes, `state.autoInProgress = false`.

---

## Endpoints and Payloads

### 1. Initiate Manual Negotiation Round
* **Method & Path**: `POST /agent/nego/manual`
* **Service**: `agents-bridge`
* **Request Payload**:
  ```json
  {
    "negociationId": "d3b07384-d113-4e4a-9c78-cf526315e123",
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "prixInitial": 12000.0,
    "prixActuel": 12000.0,
    "prixMin": 10000.0,
    "prixPropose": 9500.0,
    "roundActuel": 1,
    "roundsMax": 5,
    "historiqueOffres": []
  }
  ```
* **Response Payload (Counter-offer)**:
  ```json
  {
    "mode": "MANUAL",
    "status": "COUNTER_OFFER",
    "message": "Le vendeur propose 11500.00 MAD.",
    "prixPropose": 9500.0,
    "prixVendeur": 11500.0,
    "prixAffiche": 11500.0,
    "accordTrouve": false,
    "isFinalOffer": false,
    "roundActuel": 1,
    "roundsMax": 5
  }
  ```

### 2. Initiate Auto Negotiation Start
* **Method & Path**: `POST /agent/nego/auto/start`
* **Service**: `agents-bridge`
* **Request Payload**:
  ```json
  {
    "negociationId": "d3b07384-d113-4e4a-9c78-cf526315e123",
    "produitId": "8fa8d390-e5db-44a6-8968-3e4b39ad3480",
    "prixActuel": 12000.0,
    "prixInitial": 12000.0,
    "prixMin": 10000.0,
    "budget": 11000.0,
    "roundActuel": 1,
    "roundsMax": 5,
    "sessionId": "session_xyz"
  }
  ```
* **Response Payload (Full trace array)**:
  ```json
  {
    "mode": "AUTO",
    "status": "ACCEPTED",
    "message": "Accord trouvé automatiquement ! Prix final : 10800.00 MAD.",
    "budget": 11000.0,
    "prixFinal": 10800.0,
    "accordTrouve": true,
    "roundsUsed": 3,
    "trace": [
      {
        "round": 1,
        "buyerOffer": 8640.0,
        "sellerResponse": 11500.0,
        "buyerBehavior": "AGGRESSIVE",
        "buyerTrend": "DECLINING",
        "buyerMessage": "Je propose 8640.00 MAD.",
        "sellerMessage": "Cette offre est trop basse. Je maintiens mon prix."
      },
      {
        "round": 2,
        "buyerOffer": 9070.0,
        "sellerResponse": 11100.0,
        "buyerBehavior": "SERIOUS",
        "buyerTrend": "DECLINING",
        "buyerMessage": "Je propose 9070.00 MAD.",
        "sellerMessage": "Voici ma contre-proposition : 11100.00 MAD."
      },
      {
        "round": 3,
        "buyerOffer": 10800.0,
        "sellerResponse": 10800.0,
        "buyerBehavior": "ACCEPTED",
        "buyerTrend": "IMPROVING",
        "buyerMessage": "Je propose 10800.00 MAD.",
        "sellerMessage": "J'accepte votre offre de 10800.00 MAD."
      }
    ]
  }
  ```

---

## State Storage Mechanisms

1. **Transactional Database (PostgreSQL)**:
   * Table `negociations`: Holds metadata (`rounds`, `prix_initial`, `prix_final`, `status`, `mode`, user IDs).
   * Table `messages_negociation`: Logs every single message, timestamp, sender, price, and WebSocket read status (`seen`, `seenAt`).
2. **In-Memory Bridge Cache**:
   * The `AgentRestBridge` holds `manualStateMap` and `autoStateMap` in Java `ConcurrentHashMap` objects to track multi-round negotiations.
   * **State Cleanup Scheduler**: A background task executes every 30 minutes (`cleanupStateMap()`) and purges entries that haven't been updated for 30 minutes, keeping RAM consumption under control.

---

## Known Issues

* **Manual mode JADE loop bypass (BUG/TODO)**: The loop for AUTO negotiation runs inside the bridge thread directly, which means the JADE `AgentAcheteur` setup behavior is bypassed. JADE acts mostly as a REST service wrapper.
* **Lack of State Synchronization on Restart**: If the `agents-bridge` container restarts, all active manual and auto states in `manualStateMap` and `autoStateMap` are lost. Although the database contains messages, the bridge's local state loops will reset, causing subsequent manual messages to start from round 1.

---

## Questions / Uncertainties

* **Seller Resistance Control**: The resistance is configured by jFuzzyLogic. There is no simple way for a seller (user) to configure their agent's aggressiveness (e.g. stubborn vs. flexible) through the frontend UI yet.

---

## Next AI Assistant Notes

* The core loop is located in [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java#L800-L1034).
* The fuzzy rules are declared in `negotiation.fcl` in the `agents` resource directory.
* Check the WebSocket broker configuration in [WebSocketConfig.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/negotiation-service/src/main/java/com/auramarket/negotiation/config/WebSocketConfig.java).
