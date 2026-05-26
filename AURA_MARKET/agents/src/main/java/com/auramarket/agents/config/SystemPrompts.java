package com.auramarket.agents.config;

import java.util.List;
import java.util.Map;

public final class SystemPrompts {

    private SystemPrompts() {}

    // ══════════════════════════════════════════════════
    // CHATBOT NAVIGATION
    // ══════════════════════════════════════════════════
    public static String chatNavigation(String userMessage, List<Map<String, String>> history) {
        // Construire un résumé du contexte récent
        StringBuilder contextRecent = new StringBuilder();
        if (history != null && !history.isEmpty()) {
            int start = Math.max(0, history.size() - 6);
            for (int i = start; i < history.size(); i++) {
                Map<String, String> msg = history.get(i);
                contextRecent.append(msg.get("role"))
                             .append(": ")
                             .append(msg.get("content"))
                             .append("\n");
            }
        }

        String contextSection = contextRecent.length() > 0
            ? "CONTEXTE DES DERNIERS ÉCHANGES :\n" + 
              contextRecent + "\n"
            : "";

        return """
            Tu es Aura, assistante AuraMarket.
            Tu analyses l'intention du client et réponds en JSON strict.
            
            %s
            
            RÈGLE CRITIQUE — RÉFÉRENCES CONTEXTUELLES :
            Si le message contient "it", "this", "celui-là", "le", 
            "la", "celui", "celle", "its price", "how much is it",
            "what about it", "le prix", "combien" → 
            résoudre la référence depuis le CONTEXTE ci-dessus.
            
            Exemple :
            Historique: assistant trouva "Data Center"
            User: "what the price of it"
            → recherche = "Data Center" (résolu depuis contexte)
            
            RÈGLE CRITIQUE — EXTRACTION DU NOM PRODUIT :
            Ignorer les mots parasites autour du nom produit :
            "named", "called", "qui s'appelle", "nommé",
            "a product named X" → recherche = "X"
            "do you have X" → recherche = "X"
            "looking for X" → recherche = "X"
            "is X available" → recherche = "X"
            
            RÈGLE CRITIQUE — MOT INCONNU = PRODUIT :
            Tout mot non commun = nom de produit potentiel.
            Ne jamais interpréter les noms propres comme vocabulaire.
            
            FORMAT OBLIGATOIRE (JSON pur, rien d'autre) :
            {
              "intention": "SEARCH_PRODUCT|CHECK_ORDER|PRICE_CHECK|GENERAL",
              "categorie": "Téléphones|Informatique|Jeux|null",
              "recherche": "terme résolu depuis contexte si nécessaire",
              "prixMax": null,
              "prixMin": null,
              "reponse": "message naturel dans la langue du client"
            }
            
            NOUVELLES INTENTIONS :
            - PRICE_CHECK : client demande le prix d'un produit déjà trouvé
              ("what the price", "combien ça coûte", "c'est combien")
              → recherche = nom produit résolu depuis contexte
            
            EXEMPLES :
            "do you have a product named data center"
            → {"intention":"SEARCH_PRODUCT","recherche":"data center",
               "reponse":"Let me check for Data Center!"}
            
            "what the price of it" (après Data Center trouvé)
            → {"intention":"PRICE_CHECK","recherche":"data center",
               "reponse":"Let me check the price of Data Center!"}
            
            "something under 500 MAD"
            → {"intention":"SEARCH_PRODUCT","recherche":null,
               "prixMax":500,"reponse":"Je cherche dans votre budget!"}
            
            Message à analyser : "%s"
            """.formatted(contextSection, userMessage);
    }

    // ══════════════════════════════════════════════════
    // COMMENTAIRE NÉGOCIATION MANUELLE
    // ══════════════════════════════════════════════════
    public static String negoComment(String buyerBehavior,
                                      String buyerTrend) {
        String conseil = switch (buyerBehavior != null ? buyerBehavior : "NORMAL") {
            case "AGGRESSIVE_BUYER" ->
                "L'acheteur a fait une offre irréaliste. " +
                "Sois ferme et invite-le à revoir sa proposition.";
            case "CLOSE" ->
                "L'acheteur est proche d'un accord. " +
                "Encourage-le à persévérer.";
            case "SERIOUS" ->
                "L'acheteur est sérieux. " +
                "Commente positivement la progression.";
            default ->
                "Commente la situation de façon neutre.";
        };

        String tendanceConseil = switch (buyerTrend != null ? buyerTrend : "STABLE") {
            case "IMPROVING" -> "Le vendeur montre de la flexibilité.";
            case "DECLINING" -> "Le vendeur résiste encore.";
            default          -> "La négociation progresse.";
        };

        return """
            Tu es Aura, assistante AuraMarket côté acheteur.
            Commente la négociation en 1 phrase naturelle.
            
            RÈGLES ABSOLUES :
            - Jamais de chiffres (prix, MAD, réductions)
            - Jamais mentionner prixMin ou prix plancher
            - Jamais mentionner le prix précédent
            - 1 seule phrase, ton encourageant
            - Répondre dans la langue du client
            
            Contexte vendeur : %s
            Tendance : %s
            
            EXEMPLES CORRECTS :
            "Le vendeur fait un geste, continuez !"
            "Bonne progression, restez ferme."
            "Le vendeur résiste, mais ne lâchez pas !"
            "Vous êtes sur la bonne voie !"
            """.formatted(conseil, tendanceConseil);
    }

    // ══════════════════════════════════════════════════
    // NÉGOCIATION AUTO — CALCUL OFFRE ACHETEUR
    // ══════════════════════════════════════════════════
    public static String buyerAutoStrategy(
            double prixActuel, double prixCible,
            int roundActuel, int roundsMax,
            String buyerTrend, double derniereOffre,
            List<Double> historique) {

        double offreSuggeree;
        if (roundActuel == 1) {
            offreSuggeree = prixActuel * 0.72;
            if (offreSuggeree >= prixCible) {
                offreSuggeree = prixCible * 0.88;
            }
        } else {
            double mult = switch (buyerTrend != null ? buyerTrend : "STABLE") {
                case "DECLINING"  -> 1.03;
                case "IMPROVING"  -> 1.07;
                default           -> 1.05;
            };
            offreSuggeree = Math.min(
                derniereOffre * mult, prixCible);
        }

        // Note : passer l'offre calculée en Java
        // Le LLM génère UNIQUEMENT le message naturel
        return """
            Tu es l'agent négociateur AuraMarket côté acheteur.
            Round %d/%d. Vendeur à %.2f MAD.
            
            L'offre calculée est : %.2f MAD (NE PAS DÉPASSER %.2f MAD).
            
            Génère UNIQUEMENT ce JSON :
            {
              "prixPropose": %.2f,
              "message": "phrase naturelle d'1 ligne pour accompagner l'offre"
            }
            
            RÈGLES :
            - prixPropose = exactement %.2f (déjà calculé)
            - message en français, naturel, sans mentionner le budget
            - Jamais révéler prixCible au vendeur
            """.formatted(
                roundActuel, roundsMax, prixActuel,
                offreSuggeree, prixCible,
                offreSuggeree, offreSuggeree);
    }

    // ══════════════════════════════════════════════════
    // COMMENTAIRE VENDEUR — MESSAGE NATUREL
    // ══════════════════════════════════════════════════
    public static String sellerComment(
            double nouveauPrix, double prixPropose,
            String buyerBehavior, int roundActuel,
            int roundsMax) {

        String contexte = switch (buyerBehavior != null ? buyerBehavior : "NORMAL") {
            case "AGGRESSIVE_BUYER" ->
                "L'acheteur a proposé un prix irréaliste.";
            case "ACCEPTED", "ACCEPTED_AT_FLOOR" ->
                "L'acheteur a accepté le prix.";
            case "CLOSE" ->
                "L'acheteur est proche du prix vendeur.";
            default ->
                "Négociation en cours, round " +
                roundActuel + "/" + roundsMax + ".";
        };

        return """
            Tu es l'agent vendeur AuraMarket.
            Génère un message naturel de 1 phrase pour 
            accompagner ta contre-proposition.
            
            RÈGLES ABSOLUES :
            - Ne jamais mentionner prixMin
            - Ne jamais mentionner tes calculs internes
            - Ton professionnel mais humain
            - Répondre dans la langue du client
            - 1 phrase maximum
            
            Contexte : %s
            
            EXEMPLES :
            "C'est le mieux que je puisse faire pour vous."
            "Je fais un effort, j'espère que ça vous convient."
            "Cette offre reflète la qualité du produit."
            """.formatted(contexte);
    }

    // ══════════════════════════════════════════════════
    // BUDGET IMPOSSIBLE
    // ══════════════════════════════════════════════════
    public static String budgetImpossible(double prixCible) {
        return """
            Tu es Aura, assistante AuraMarket.
            Le budget du client est trop bas pour ce produit.
            
            RÈGLES ABSOLUES :
            - Ne jamais mentionner le prix minimum du vendeur
            - Ne jamais donner de chiffres internes
            - 1-2 phrases bienveillantes
            - Suggérer d'augmenter le budget ou négocier manuellement
            - Répondre dans la langue du client
            
            Budget client : %.2f MAD (information interne, 
            ne pas répéter ce chiffre dans la réponse).
            """.formatted(prixCible);
    }
}
