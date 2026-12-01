import javax.crypto.BadPaddingException;
import javax.crypto.IllegalBlockSizeException;
import javax.crypto.NoSuchPaddingException;
import javax.crypto.SecretKey;
import java.security.*;

public interface CryptoEntity {
    KeyPair generateKeyPair() throws NoSuchAlgorithmException;
    SecretKey generateAESKey() throws NoSuchAlgorithmException;
    String encryptUsingAESKey(String message);
    String decryptUsingAESKey(String ciphertext);
    void encryptUsingRSAPublic();
    void decryptUsingRSAPrivate();
    String sha256(String message) throws NoSuchAlgorithmException;

    //...

    EncryptedMessage encryptMessageWithPublicKey(String message, PublicKey publicKey) throws NoSuchPaddingException, NoSuchAlgorithmException, InvalidAlgorithmParameterException, InvalidKeyException, IllegalBlockSizeException, BadPaddingException;
    EncryptedMessage encryptMessageWithPublicKeyAndSign(String message, PublicKey publicKey) throws NoSuchPaddingException, NoSuchAlgorithmException, InvalidAlgorithmParameterException, InvalidKeyException, IllegalBlockSizeException, BadPaddingException;
    String decryptMessage(String encryptedKey, String iv, String ciphertext);
    String decryptMessageAndCheckSignature(String message, PublicKey publicKey);

    String signMessage();
}
