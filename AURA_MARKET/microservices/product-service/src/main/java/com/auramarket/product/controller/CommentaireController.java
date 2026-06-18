package com.auramarket.product.controller;

import com.auramarket.product.entity.Commentaire;
import com.auramarket.product.repository.CommentaireRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.HashMap;
import java.util.UUID;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpEntity;

@RestController
@RequestMapping("/products")
public class CommentaireController {

    @Autowired
    private CommentaireRepository commentaireRepository;

    @GetMapping("/{produitId}/comments")
    public ResponseEntity<List<Commentaire>> getCommentsByProduit(@PathVariable UUID produitId) {
        return ResponseEntity.ok(commentaireRepository.findByProduitIdOrderByDatePublicationDesc(produitId));
    }

    private final RestTemplate restTemplate = new RestTemplate();
    private final String agentsBridgeUrl = "http://agents-bridge:8085";

    @PostMapping("/{produitId}/comments")
    public ResponseEntity<?> addComment(@PathVariable UUID produitId, @RequestBody Commentaire commentaire) {
        commentaire.setProduitId(produitId);

        try {
            Map<String, Object> payload = new HashMap<>();
            payload.put("type", "COMMENTAIRE");
            payload.put("texte", commentaire.getTexte());
            payload.put("note", commentaire.getNote());
            
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(org.springframework.http.MediaType.APPLICATION_JSON);
            org.springframework.http.HttpEntity<Map<String, Object>> entity = new org.springframework.http.HttpEntity<>(payload, headers);
            
            ResponseEntity<Map> agentResponse = restTemplate.postForEntity(agentsBridgeUrl + "/agent/securite/verifier", entity, Map.class);
            Map<String, Object> responseBody = agentResponse.getBody();
            
            if (responseBody != null && "AUTHENTIQUE".equals(responseBody.get("statut"))) {
                return ResponseEntity.ok(commentaireRepository.save(commentaire));
            } else {
                return ResponseEntity.status(org.springframework.http.HttpStatus.FORBIDDEN).body(responseBody);
            }
        } catch (Exception e) {
            System.err.println("Error calling AgentSecurite: " + e.getMessage());
            Map<String, Object> errorRes = new HashMap<>();
            errorRes.put("statut", "ERREUR");
            return ResponseEntity.status(org.springframework.http.HttpStatus.FORBIDDEN).body(errorRes);
        }
    }
}
