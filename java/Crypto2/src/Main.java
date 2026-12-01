import javax.crypto.BadPaddingException;
import javax.crypto.IllegalBlockSizeException;
import javax.crypto.NoSuchPaddingException;
import java.security.InvalidAlgorithmParameterException;
import java.security.InvalidKeyException;
import java.security.NoSuchAlgorithmException;

public class Main {
    public static void main(String[] args) throws NoSuchAlgorithmException, NoSuchPaddingException, InvalidAlgorithmParameterException, InvalidKeyException, IllegalBlockSizeException, BadPaddingException {
        String text1 = "buna dimineata";

        Sha256Generator sha256Generator = new Sha256Generator();
        String hash1 = sha256Generator.hash(text1);

        System.out.println(hash1);

        ProtocolTest1 protocolTest1 = new ProtocolTest1();
        protocolTest1.run();
    }
}