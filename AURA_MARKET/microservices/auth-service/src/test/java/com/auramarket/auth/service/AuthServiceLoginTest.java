package com.auramarket.auth.service;

import com.auramarket.auth.dto.AccountRequest;
import com.auramarket.auth.dto.AuthRequest;
import com.auramarket.auth.entity.Role;
import com.auramarket.auth.entity.Utilisateur;
import com.auramarket.auth.repository.UtilisateurRepository;
import com.auramarket.auth.security.JwtUtil;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.Spy;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

@ExtendWith(MockitoExtension.class)
class AuthServiceLoginTest {

    private static final String EMAIL = "user@example.com";
    private static final String REAL_PASSWORD = "un-vrai-mot-de-passe";

    /** The fixed password that used to open every account, encoded so it isn't advertised here. */
    private static final String OLD_FIXED_PASSWORD =
            new String(Base64.getDecoder().decode("cGFzc3dvcmQxMjM="), StandardCharsets.UTF_8);

    @Mock
    private UtilisateurRepository utilisateurRepository;
    @Mock
    private JwtUtil jwtUtil;
    @Spy
    private PasswordEncoder passwordEncoder = new BCryptPasswordEncoder(4);
    @InjectMocks
    private AuthService authService;

    private Utilisateur user;

    @BeforeEach
    void setUp() {
        user = new Utilisateur(EMAIL, passwordEncoder.encode(REAL_PASSWORD), Role.ACHETEUR);
        user.setId(UUID.randomUUID());
        lenient().when(utilisateurRepository.findByEmail(EMAIL)).thenReturn(Optional.of(user));
        lenient().when(jwtUtil.generateToken(anyString(), anyString(), anyString())).thenReturn("token");
    }

    @Test
    void realPasswordOpensTheAccount() {
        assertEquals("token", authService.login(request(REAL_PASSWORD)).getToken());
    }

    @Test
    void oldFixedPasswordNoLongerOpensTheAccount() {
        assertThrows(RuntimeException.class, () -> authService.login(request(OLD_FIXED_PASSWORD)));
        verify(jwtUtil, never()).generateToken(any(), any(), any());
    }

    @Test
    void oldFixedPasswordDoesNotOpenASeededAccountWithoutAPassword() {
        user.setMdpHash("MOT_DE_PASSE_NON_DEFINI");
        assertThrows(RuntimeException.class, () -> authService.login(request(OLD_FIXED_PASSWORD)));
        verify(jwtUtil, never()).generateToken(any(), any(), any());
    }

    @Test
    void missingPasswordIsRefused() {
        assertThrows(RuntimeException.class, () -> authService.login(request(null)));
    }

    @Test
    void anAccountCannotBeCreatedWithoutAPassword() {
        AccountRequest account = new AccountRequest();
        account.setEmail("nouveau@example.com");
        account.setRole("ACHETEUR");
        assertThrows(RuntimeException.class, () -> authService.createAccount(account));
        verify(utilisateurRepository, never()).save(any());
    }

    @Test
    void demoAccountGetsItsPasswordFromTheConfiguration() {
        Utilisateur demo = demoAccount("MOT_DE_PASSE_NON_DEFINI");
        new DemoAccountInitializer(utilisateurRepository, passwordEncoder, "mot-de-passe-demo").run(null);
        assertTrue(passwordEncoder.matches("mot-de-passe-demo", demo.getMdpHash()));
    }

    @Test
    void demoAccountStaysLockedWithoutConfiguration() {
        Utilisateur demo = demoAccount("MOT_DE_PASSE_NON_DEFINI");
        new DemoAccountInitializer(utilisateurRepository, passwordEncoder, "").run(null);
        assertEquals("MOT_DE_PASSE_NON_DEFINI", demo.getMdpHash());
        verify(utilisateurRepository, never()).save(any());
    }

    @Test
    void demoAccountKeepsAPasswordItAlreadyHas() {
        Utilisateur demo = demoAccount(passwordEncoder.encode("deja-choisi"));
        new DemoAccountInitializer(utilisateurRepository, passwordEncoder, "mot-de-passe-demo").run(null);
        assertTrue(passwordEncoder.matches("deja-choisi", demo.getMdpHash()));
        assertFalse(passwordEncoder.matches("mot-de-passe-demo", demo.getMdpHash()));
    }

    private Utilisateur demoAccount(String hash) {
        Utilisateur demo = new Utilisateur("admin@auramarket.com", hash, Role.SUPERVISEUR);
        lenient().when(utilisateurRepository.findByEmail("admin@auramarket.com")).thenReturn(Optional.of(demo));
        return demo;
    }

    private static AuthRequest request(String password) {
        AuthRequest request = new AuthRequest();
        request.setEmail(EMAIL);
        request.setMdp(password);
        return request;
    }
}
