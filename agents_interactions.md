# Dynamique et Relations des Agents - AuraMarket

Dans l'architecture actuelle d'AuraMarket, il n'y a pas formellement "d'Agent Acheteur" codé en Java/JADE. Le système est asymétrique : l'**Acheteur est Vous (l'humain)** interagissant via l'interface web, et **le Vendeur est le Bot Logiciel (l'Agent IA)**. 

Cependant, il serait faux de dire que l'Acheteur ne fait face qu'à un seul agent. En réalité, quand vous négociez, vos requêtes traversent un véritable "conseil d'administration" composé de **3 Agents** travaillant en équipe.

---

## 1. Comment ces Agents interagissent-ils ? (La Logique de Flux)

### Étape A : La Préparation (AgentOffre)
Bien avant que l'acheteur n'entre dans le magasin, le vendeur humain (le gérant de la boutique) ajoute un produit. L'**`AgentOffre`** intervient dans son dos pour lui murmurer à l'oreille : *"Sur la base des prix du marché actuel pour cette catégorie de produit, je te suggère de fixer ton prix public à X € pour déclencher une vente rapide."*

### Étape B : Le Garde du Corps (AgentSecurite)
Quand l'Acheteur tape sa première offre (ex: 50€) sur le site Angular, ce n'est pas le Vendeur qui reçoit le message en premier. C'est le pare-feu : l'**`AgentSecurite`**. 
Son rôle exclusif est l'audit. Si l'offre est une erreur de frappe ridicule (ex: 1€) ou une anomalie (200% du prix), l'AgentSecurite la rejette sèchement et propose à l'interface de guider l'acheteur vers un prix raisonnable. **Il protège l'Agent Vendeur de perdre son temps avec les trolls.**

### Étape C : Le Négociateur (AgentNegociation)
Une fois que l'`AgentSecurite` a donné son feu vert, le véritable "cerveau" prend le relais : l'**`AgentNegociation`**.
- Il lit l'historique complet de ce que l'humain vient de faire.
- Il utilise sa Logique Floue (Fuzzy Logic) pour jauger le comportement psychologique de l'acheteur (Est-il radin ? Coopératif ?).
- En une fraction de seconde, il consulte son *"Bottom Line"* dicté par le propriétaire (`prixMin`), calcule sa riposte, et répond sur le chat.

---

## 2. Cas d'Usage Pratique (Use Case) : "La Survie du Plancher"

**Le Contexte :** 
Le gestionnaire de la boutique vend une *PlayStation 5*.
Il fixe deux règles dans la base de données : Prix de base affiché = **500€**. Prix minimum acceptable secret (`prixMin`) = **400€**.

### Le Déroulement du Chat :

| Action  | Qui Parle ? | Logique Interne JADE |
| :--- | :--- | :--- |
| **Offre 1** | *Acheteur Humain* | "Je te propose 10€ !" |
| **Interception**| `AgentSecurite` | *Analyse : "10€ équivaut à 2% de 500€. C'est un Red Flag."*<br>Il bloque le message. L'interface affiche : *"Offre déraisonnable."* |
| **Offre 2** | *Acheteur Humain* | "Désolé. Je propose 250€." |
| **Validation** | `AgentSecurite` | *Analyse : "50% de baisse, le seuil tolère cela."* Le message passe au vendeur. |
| **Riposte** | `AgentNegociation` | *Analyse : "Il propose 250€ (Écart ÉNORME). Mon prixMin est de 400€. Je fais le dur."*<br>Fuzzy Logic -> Taux de concession minuscule (1%). |
| **Chat AI** | *L'Agent (en Blanc)*| "C'est bien trop bas. Ma contre-proposition est de **495€**." |
| **Offre 3** | *Acheteur Humain* | "Bon ok, je fais un effort... Je mets 350€ !" |
| **Analyse** | `AgentNegociation` | *Analyse d'historique : "Il est passé de 250€ à 350€. Il est TRÈS coopératif."*<br>Le système lui attribue le **Bonus de Renforcement (+0.05)**. L'agent lâche une grosse concession en récompense. |
| **Chat AI** | *L'Agent (en Blanc)*| "Je vois que vous êtes sérieux. Faisons affaire pour **430€**." |
| **Offre 4** | *Acheteur Humain* | "Allez ! 400€ et on n'en parle plus !" |
| **Conclusion** | `AgentNegociation` | *Analyse : "Le candidat atteint EXACTEMENT mon Guard Bottom Line (prixMin = 400€)."* |
| **Chat AI** | *L'Agent (en Blanc)*| "D'accord, c'est mon prix plancher. Accepté à **400€**." |

### 🛠️ En Résumé
Il n'existe qu'un seul "Agent IA Vendeur" visible, mais l'acheteur affronte un écosystème invisible qui **Cote le Marché (Offre)**, **Bloque le Spam (Sécurité)**, et **Riposte de façon psycho-cognitive (Négociation)**.
