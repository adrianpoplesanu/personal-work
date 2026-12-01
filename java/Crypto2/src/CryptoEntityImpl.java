import logs.LogUtil;

import javax.crypto.*;
import javax.crypto.spec.GCMParameterSpec;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.Base64;
import java.util.HexFormat;

public class CryptoEntityImpl implements CryptoEntity {
    private PublicKey rsaPublicKey;
    private PrivateKey rsaPrivateKey;

    private SecretKey aesKey;

    @Override
    public KeyPair generateKeyPair() throws NoSuchAlgorithmException {
        KeyPairGenerator generator = KeyPairGenerator.getInstance("RSA");
        generator.initialize(2048);

        KeyPair pair = generator.generateKeyPair();

        rsaPublicKey = pair.getPublic();
        rsaPrivateKey = pair.getPrivate();

        return pair;
    }

    @Override
    public SecretKey generateAESKey() throws NoSuchAlgorithmException {
        KeyGenerator keyGenerator = KeyGenerator.getInstance("AES");
        keyGenerator.init(256);

        aesKey = keyGenerator.generateKey();

        return aesKey;
    }

    @Override
    public String encryptUsingAESKey(String message) {
        return "";
    }

    @Override
    public String decryptUsingAESKey(String ciphertext) {
        return "";
    }

    @Override
    public void encryptUsingRSAPublic() {

    }

    @Override
    public void decryptUsingRSAPrivate() {

    }

    @Override
    public String sha256(String message) throws NoSuchAlgorithmException {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");

        byte[] hash = digest.digest(message.getBytes(StandardCharsets.UTF_8));

        StringBuilder hex = new StringBuilder();
        for (byte b: hash) {
            hex.append(String.format("%02x", b));
        }

        return hex.toString();
    }

    @Override
    public EncryptedMessage encryptMessageWithPublicKey(String message, PublicKey publicKey) throws NoSuchPaddingException, NoSuchAlgorithmException, InvalidAlgorithmParameterException, InvalidKeyException, IllegalBlockSizeException, BadPaddingException {
        String aesKeyHex = HexFormat.of().formatHex(aesKey.getEncoded());
        LogUtil.log("AES Key", aesKeyHex);

        byte[] iv = new byte[12];
        SecureRandom random = new SecureRandom();
        random.nextBytes(iv);

        Cipher aesCipher = Cipher.getInstance("AES/GCM/NoPadding");
        aesCipher.init(
                Cipher.ENCRYPT_MODE,
                aesKey,
                new GCMParameterSpec(128, iv)
        );

        byte[] ciphertext = aesCipher.doFinal(message.getBytes(StandardCharsets.UTF_8));

        Cipher rsaCipher = Cipher.getInstance("RSA/ECB/OAEPWithSHA-256AndMGF1Padding");
        rsaCipher.init(Cipher.ENCRYPT_MODE, rsaPublicKey);

        byte[] encryptedKey = rsaCipher.doFinal(aesKey.getEncoded());

        return new EncryptedMessage(
                Base64.getEncoder().encodeToString(encryptedKey),
                Base64.getEncoder().encodeToString(iv),
                Base64.getEncoder().encodeToString(ciphertext));
    }

    @Override
    public EncryptedMessage encryptMessageWithPublicKeyAndSign(String message, PublicKey publicKey) throws NoSuchPaddingException, NoSuchAlgorithmException, InvalidAlgorithmParameterException, InvalidKeyException, IllegalBlockSizeException, BadPaddingException {
        String aesKeyHex = HexFormat.of().formatHex(aesKey.getEncoded());
        LogUtil.log("AES Key", aesKeyHex);

        byte[] iv = new byte[12];
        SecureRandom random = new SecureRandom();
        random.nextBytes(iv);

        Cipher aesCipher = Cipher.getInstance("AES/GCM/NoPadding");
        aesCipher.init(
                Cipher.ENCRYPT_MODE,
                aesKey,
                new GCMParameterSpec(128, iv)
        );

        byte[] ciphertext = aesCipher.doFinal(message.getBytes(StandardCharsets.UTF_8));

        Cipher rsaCipher = Cipher.getInstance("RSA/ECB/OAEPWithSHA-256AndMGF1Padding");
        rsaCipher.init(Cipher.ENCRYPT_MODE, rsaPublicKey);

        byte[] encryptedKey = rsaCipher.doFinal(aesKey.getEncoded());

        return new EncryptedMessage(
                Base64.getEncoder().encodeToString(encryptedKey),
                Base64.getEncoder().encodeToString(iv),
                Base64.getEncoder().encodeToString(ciphertext));
    }

    @Override
    public String decryptMessage(String ciphertext) {
        return "";
    }

    @Override
    public String decryptMessageAndCheckSignature(String message, PublicKey publicKey) {
        return "";
    }

    public PublicKey getRsaPublicKey() {
        return rsaPublicKey;
    }

    public void setRsaPublicKey(PublicKey rsaPublicKey) {
        this.rsaPublicKey = rsaPublicKey;
    }

    public PrivateKey getRsaPrivateKey() {
        return rsaPrivateKey;
    }

    public void setRsaPrivateKey(PrivateKey rsaPrivateKey) {
        this.rsaPrivateKey = rsaPrivateKey;
    }

    public SecretKey getAesKey() {
        return aesKey;
    }

    public void setAesKey(SecretKey aesKey) {
        this.aesKey = aesKey;
    }
}
