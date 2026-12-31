package com.auramarket.auth.service;

import com.auramarket.auth.entity.Utilisateur;
import com.auramarket.auth.repository.UtilisateurRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;

/**
 * Gives the seeded demo accounts a real password at startup, taken from the
 * DEMO_ACCOUNTS_PASSWORD environment variable. The SQL seeds hold no usable hash,
 * so without the variable nobody can log in to these accounts.
 * An account that already has a valid BCrypt hash is never changed.
 */
@Component
public class DemoAccountInitializer implements ApplicationRunner {

    static final List<String> DEMO_EMAILS = List.of(
            "admin@auramarket.com", "vendeur@auramarket.com", "acheteur@auramarket.com");

    private static final Pattern BCRYPT = Pattern.compile("\\A\\$2[aby]?\\$\\d\\d\\$[./0-9A-Za-z]{53}\\z");
    private static final Logger log = LoggerFactory.getLogger(DemoAccountInitializer.class);

    private final UtilisateurRepository utilisateurRepository;
    private final PasswordEncoder passwordEncoder;
    private final String demoPassword;

    public DemoAccountInitializer(UtilisateurRepository utilisateurRepository,
                                  PasswordEncoder passwordEncoder,
                                  @Value("${demo.accounts.password:}") String demoPassword) {
        this.utilisateurRepository = utilisateurRepository;
        this.passwordEncoder = passwordEncoder;
        this.demoPassword = demoPassword;
    }

    @Override
    public void run(ApplicationArguments args) {
        for (String email : DEMO_EMAILS) {
            Optional<Utilisateur> found = utilisateurRepository.findByEmail(email);
            if (found.isEmpty() || BCRYPT.matcher(found.get().getMdpHash()).matches()) {
                continue;
            }
            if (demoPassword == null || demoPassword.isBlank()) {
                log.warn("Demo account {} has no password: set DEMO_ACCOUNTS_PASSWORD and restart to use it", email);
                continue;
            }
            Utilisateur user = found.get();
            user.setMdpHash(passwordEncoder.encode(demoPassword));
            utilisateurRepository.save(user);
            log.info("Password set for demo account {}", email);
        }
    }
}
