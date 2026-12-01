public class EncryptedMessage {
    private final String encryptedAesKey;
    private final String iv;
    private final String ciphertext;
    private String signature;

    public EncryptedMessage(String encryptedAesKey, String iv, String ciphertext) {
        this.encryptedAesKey = encryptedAesKey;
        this.iv = iv;
        this.ciphertext = ciphertext;
        this.signature = null;
    }

    public EncryptedMessage(String encryptedAesKey, String iv, String ciphertext, String signature) {
        this.encryptedAesKey = encryptedAesKey;
        this.iv = iv;
        this.ciphertext = ciphertext;
        this.signature = signature;
    }

    public String getEncryptedAesKey() {
        return encryptedAesKey;
    }

    public String getIv() {
        return iv;
    }

    public String getCiphertext() {
        return ciphertext;
    }

    public String getSignature() {
        return signature;
    }

    public void setSignature(String signature) {
        this.signature = signature;
    }

    @Override
    public String toString() {
        return "EncryptedMessage{" +
                "encryptedAesKey='" + encryptedAesKey + '\'' +
                ", iv='" + iv + '\'' +
                ", ciphertext='" + ciphertext + '\'' +
                ", signature='" + signature + '\'' +
                '}';
    }
}
