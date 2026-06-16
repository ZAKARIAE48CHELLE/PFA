# Chatbot Prompt Strategy and Semantic Processing

This document explains the intent detection engine, keyword purification heuristics, semantic keyword mappings, and prompt templates used by the AI chatbot widget (`Aura`).

---

## Chatbot Core Architecture

The chatbot (`Aura`) operates on the frontend using a widget. It connects to the REST Bridge endpoint `/agent/chat/navigate` which routes requests to `KimiService.java`.

The system runs a local instance of **Ollama** using the consolidated model **`auramarket-agent`**. This model consolidates the functions of standard chat and negotiation agents to optimize VRAM usage on local developer GPUs (such as RTX 3070 8GB).

---

## Intent Detection Pipeline

When a user submits a message, `KimiService` executes the intent detection pipeline:

```
[User Message] ---> [KimiService.detectNavigationIntent] ---> [Ollama API]
                                                                  |
                                                                  v
+------------------+ <--- [Parse JSON Block] <--- [Raw LLM Response (think block removed)]
| Intent Matches?  |
+--------+---------+
         |
         +---> (YES) ---> Execute Intent Query (Product Search, Check Order, etc.)
         |
         +---> (NO)  ---> Apply Regex Fallbacks & Semantic Cleaners
```

### Prompt Strategy (`SystemPrompts.chatNavigation`)
The chatbot is prompted to identify the user's intent and output a strict JSON block. It tracks context history (up to 10 recent messages) to resolve pronouns (e.g. "it", "this", "celui-là") dynamically.

```json
{
  "intention": "SEARCH_PRODUCT|CHECK_ORDER|PRICE_CHECK|GENERAL",
  "categorie": "Téléphones|Informatique|Jeux|null",
  "recherche": "terme résolu depuis contexte si nécessaire",
  "prixMax": null,
  "prixMin": null,
  "reponse": "message naturel dans la langue du client"
}
```

---

## Backend Fallback Cleaners

If the LLM times out, fails, or returns invalid JSON, the bridge invokes native Java helper methods:

### 1. Query Purification (`cleanProductSearchQuery`)
Cleans noise phrases, currency notations, and generic filler words from the user's query:
* **Input**: `"Bonjour, est-ce que vous avez un ordinateur portable s'il vous plaît ?" `
* **Output**: `"ordinateur"`
* **Noise Filters**: Removes Darija keywords (`wach kayn`, `kayn`), French query words (`vous avez`, `je cherche`), English query words (`do you have`, `gimme`), and currency markers (`mad`, `dh`).

### 2. Semantic Keyword Mapping (`normalizeProductKeyword`)
Maps user queries to normalized catalog categories or keywords to prevent search misses due to typos or language differences:
* **Computer family**: `"ordinator"`, `"computer"`, `"laptop"`, `"pc"`, `"notebook"` $\rightarrow$ **`"ordinateur"`**
* **iPhone family**: `"iphoe"`, `"iphone"`, `"apple phone"`, `"i phone"` $\rightarrow$ **`"iphone"`**
* **Generic phone**: `"phone"`, `"telephone"`, `"smartphone"`, `"mobile"` $\rightarrow$ **`"telephone"`**
* **Samsung family**: `"samsung"`, `"galaxy"` $\rightarrow$ **`"samsung"`**
* **Shoes family**: `"sneaker"`, `"basket"`, `"shoe"`, `"shoes"` $\rightarrow$ **`"chaussures"`**

### 3. Price Range Extractor (`extractPriceMax`)
Regex parser to extract price caps directly from text if the user requests a budget limit:
* **Regex**: `(\d{3,7})\s*(mad|dh)?`
* **Trigger words**: Matches if the sentence contains `"under"`, `"less than"`, `"moins de"`, `"max"`, or `"budget"`. For example, `"iphone under 5000 MAD"` sets `priceMax = 5000.0`.

---

## Fuzzy Search Catalog Fallback

If the product service returns 0 results for a search query, `AgentRestBridge` triggers a **local fuzzy search check**:
1. Fetches the entire product catalog from the Product Service.
2. Loops through products and calculates Levenshtein Similarity between the cleaned query and the product titles.
3. If the similarity is above the threshold ($\text{similarity} \ge 0.75$), it suggests the best match:
   * **French**: `"Je n’ai pas trouvé « iphoe ». Vouliez-vous dire « iPhone 15 Pro » ?"`
   * **English**: `"I couldn’t find “iphoe”. Did you mean “iPhone 15 Pro”?"`
4. The suggested product is rendered directly in the chat window.

---

## Known Bugs and Weak Cases

* **Think Block Noise (DeepSeek-R1)**: Local models like DeepSeek-R1 output reasoning chains inside `<think>...</think>` tags. The bridge strips these tags using `cleanedResponse = cleanedResponse.replaceAll("(?s)<think>.*?</think>", "").trim()`. If the LLM splits the think tags or doesn't close them properly due to generation length limits, the reasoning text may leak into the user's chat window.
* **Numerical query bugs**: If the user types a message containing only numbers (e.g. `"15"`), the intent parser may mistake it for a search term. A check is in place to clear search queries that contain only numbers unless a product matches it explicitly.

---

## Questions / Uncertainties

* **Latency**: The Ollama API connect and read timeouts are set to 8 seconds for intent detection and chat responses. Under high CPU/GPU loads, the model may fail to respond within this window, causing the system to fall back to static responses.

---

## Next AI Assistant Notes

* The primary entry point for chat navigation queries is `AgentRestBridge.chatNavigate(...)`: [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java#L378).
* To adjust semantic keyword mappings, check `normalizeProductKeyword(...)`: [AgentRestBridge.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/bridge/AgentRestBridge.java#L1228).
* Prompt templates are defined in [SystemPrompts.java](file:///d:/EMSI/S8/PFA/PFA/AURA_MARKET/agents/src/main/java/com/auramarket/agents/config/SystemPrompts.java).
