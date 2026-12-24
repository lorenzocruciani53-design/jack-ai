import com.android.apksig.ApkSigner;
import com.android.apksig.ApkVerifier;

import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.PrivateKey;
import java.security.cert.X509Certificate;
import java.util.Base64;
import java.util.List;

/**
 * Firma l'APK di Jack con la chiave fissa, su questo PC (scripts/firma_android.py): la chiave non esce mai da qui.
 * Uso: java -cp apksig.jar FirmaApk.java entrata.apk uscita.apk, e sull'ingresso la password (prima riga) e la chiave in base64
 * (seconda riga): cosi' non passano dal disco ne' dall'elenco dei programmi aperti.
 * Stampa solo l'impronta (pubblica) del certificato, mai la password.
 */
public class FirmaApk {
    public static void main(String[] a) throws Exception {
        BufferedReader ingresso = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        char[] password = ingresso.readLine().trim().toCharArray();
        KeyStore chiavi = KeyStore.getInstance("PKCS12");
        chiavi.load(new ByteArrayInputStream(Base64.getDecoder().decode(ingresso.readLine().trim())), password);
        String nome = chiavi.aliases().nextElement();
        PrivateKey chiave = (PrivateKey) chiavi.getKey(nome, password);
        X509Certificate certificato = (X509Certificate) chiavi.getCertificate(nome);
        new ApkSigner.Builder(List.of(new ApkSigner.SignerConfig.Builder("JACK", chiave, List.of(certificato)).build()))
            .setInputApk(new File(a[0])).setOutputApk(new File(a[1]))
            .setV1SigningEnabled(true).setV2SigningEnabled(true).setV3SigningEnabled(true)
            .build().sign();
        ApkVerifier.Result r = new ApkVerifier.Builder(new File(a[1])).build().verify();
        if (!r.isVerified()) {
            System.err.println("Firma non valida: " + r.getErrors());
            System.exit(1);
        }
        StringBuilder impronta = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(r.getSignerCertificates().get(0).getEncoded())) {
            impronta.append(String.format("%02x", b));
        }
        System.out.println("FIRMATO " + impronta + " v1=" + r.isVerifiedUsingV1Scheme() + " v2=" + r.isVerifiedUsingV2Scheme()
            + " v3=" + r.isVerifiedUsingV3Scheme());
    }
}
