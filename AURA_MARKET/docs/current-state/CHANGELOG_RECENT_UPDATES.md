# Recent Updates Changelog

This document summarizes the recent updates, refactorings, and bug fixes implemented in the AuraMarket repository.

---

## 1. Negotiation Price Basis Fix

* **Issue**: When a product had an active promotion price (`prixOffre`), the negotiation engine was ignoring it and starting negotiations from the basecatalog price (`prix`).
* **Fix**: Implemented the **effective price logic** on both the frontend and backend:
  * Added `getPrixNegociationBase()` and `isHasActiveOffer()` transient helpers in `Produit.java`.
  * Updated `AgentRestBridge.java` manual and auto endpoints to fetch the product and resolve the base price from the effective price helper.
  * Updated the Angular detail-produit page to initiate negotiations using `prixNegociationBase`.

---

## 2. Separation of Manual and Auto Modes

* **Update**: Re-architected how the system handles the JADE state for manual and auto modes:
  * **Manual mode JADE loop bypass**: For manual rounds, the REST Bridge directly queries `AgentNegociation`.
  * **Auto mode isolation**: The auto negotiation loop is executed in a single REST transaction to prevent HTTP timeouts. The session state is isolated from the manual session by appending `_auto` to the negotiation ID, preventing collisions in the JADE state maps.

---

## 3. WebSockets Real-Time Notifications

* **Update**: Integrated real-time notifications via SockJS and STOMP:
  * Added `SimpMessagingTemplate` in backend `NegociationService.java`.
  * Broadcats user events to `/topic/user/{userId}/notifications` (events: `NEW_CONVO`, `NEW_MESSAGE`, `NEGO_ACCEPTED`, `NEGO_CLOSED`).
  * Broadcats messages to `/topic/negotiation/{negoId}` and read receipts to `/topic/negotiation/{negoId}/seen`.
  * Implemented StompJS subscriptions in `DashboardAcheteurComponent` and `SellerDashboardComponent` to append messages dynamically and display toast alerts without full page reloads.

---

## 4. Status Filtering on Dashboards

* **Update**: Implemented filters on the buyer and seller dashboards:
  * Added status filters (`ALL`, `OPEN`, `ACCEPTED`, `CLOSED`) on both dashboards.
  * The Angular templates filter items locally and highlight the active selection.

---

## 5. Chatbot Improvements & LLM Model Consolidation

* **Update**: Standardized LLM configurations:
  * Map both the chat model (`MODEL_CHAT`) and negotiation model (`MODEL_NEGO`) to a single consolidated model **`auramarket-agent`** in `KimiService.java`.
  * This consolidation reduces VRAM consumption, preventing out-of-memory crashes on RTX 3070 8GB GPUs.
  * Improved regex fallbacks and semantic mappings for category keywords.

---

## Questions / Uncertainties

* **Database Schema Migrations**: No database migration tool (like Flyway or Liquibase) is configured. Table modifications are applied on startup by Hibernate DDL updates, which can be risky for production environments.

---

## Next AI Assistant Notes

* Review the git commit logs or system error telemetry in [errors-dashboard.ts](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/frontend/src/app/features/supervisor-dashboard/errors-dashboard/errors-dashboard.ts) to see recent runtime exceptions.
* To check the database schema generation config, inspect [init-db.sql](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/microservices/init-db.sql).
