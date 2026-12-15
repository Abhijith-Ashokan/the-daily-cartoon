package local.tdc.storage;

import java.util.Arrays;
import java.util.UUID;
import static java.nio.charset.StandardCharsets.UTF_8;

// One fixed test record, never a path or a product database.
final class Snapshot {
    private static final String PREFIX = "{\"version\":1,\"record\":";

    static byte[] encode(UUID id, byte[] video) throws Exception {
        return (PREFIX + new String(Transaction.metadata(id.toString(), video), UTF_8) + "}")
            .getBytes(UTF_8);
    }

    static UUID recover(byte[] record, byte[] video) throws Exception {
        String text = new String(record, UTF_8);
        String start = PREFIX + "{\"id\":\"";
        Transaction.require(text.startsWith(start) && text.length() >= start.length() + 36);
        UUID id = UUID.fromString(text.substring(start.length(), start.length() + 36));
        Transaction.require(Arrays.equals(record, encode(id, video)));
        return id;
    }
}
