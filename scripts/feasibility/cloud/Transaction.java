package local.tdc.storage;

import java.io.*;
import java.nio.file.Files;
import java.security.*;
import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

// A fixed synthetic library. No paths or identities from untrusted metadata.
final class Transaction {
    private final File root;
    private final byte[] original, incoming, current, next;
    static final String[] STAGES = {"media", "metadata", "finalize"};

    Transaction(File root, byte[] original, byte[] incoming) throws Exception {
        this.root = root;
        this.original = original;
        this.incoming = incoming;
        current = metadata("active", original);
        next = metadata("candidate", incoming);
    }

    static byte[] metadata(String id, byte[] media) throws Exception {
        StringBuilder hex = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(media))
            hex.append(String.format(Locale.ROOT, "%02x", b & 255));
        return ("{\"id\":\"" + id + "\",\"sha256\":\"" + hex + "\"}").getBytes(UTF_8);
    }

    static void require(boolean valid) throws IOException {
        if (!valid) throw new IOException("unexpected fixture state");
    }

    private File file(String name) { return new File(root, name); }

    private FileOutputStream begin(String name, byte[] data) throws IOException {
        File target = file(name);
        require(target.createNewFile());
        FileOutputStream stream = new FileOutputStream(target);
        try {
            stream.write(data);
            stream.getFD().sync();
            return stream;
        } catch (IOException e) {
            stream.close();
            throw e;
        }
    }

    private void put(String name, byte[] data) throws IOException {
        begin(name, data).close();
        verify(name, data);
    }

    private void verify(String name, byte[] expected) throws IOException {
        File target = file(name);
        require(target.length() == expected.length &&
            MessageDigest.isEqual(Files.readAllBytes(target.toPath()), expected));
    }

    void initialize() throws IOException {
        require(root.mkdir() && incoming.length > 65536 && !Arrays.equals(original, incoming));
        put("active.mp4", original);
        put("active.json", current);
        put("source.mp4", incoming);
        put("active.commit", current);
        byte[] bad = incoming.clone();
        bad[0] ^= 1;
        put("bad.part", bad);
        require(!file("active.mp4").createNewFile());
        if (file("ACTIVE.MP4").exists()) require(!file("ACTIVE.MP4").createNewFile());
        verify("active.mp4", original);
    }

    // Leave the last synced file open across the host-controlled virtual eject.
    FileOutputStream interrupt(String stage) throws IOException {
        require(Arrays.asList(STAGES).contains(stage));
        put(stage + ".intent", next);
        if (stage.equals("media"))
            return begin("media.part", Arrays.copyOf(incoming, 65536));
        put(stage + ".part", incoming);
        if (stage.equals("metadata"))
            return begin("metadata.json.part", Arrays.copyOf(next, 9));
        put("finalize.json.part", next);
        // Both candidate files have reached their destination. The commit is torn.
        Files.move(file("finalize.part").toPath(), file("candidate.mp4").toPath());
        Files.move(file("finalize.json.part").toPath(), file("candidate.json").toPath());
        return begin("candidate.commit", Arrays.copyOf(next, 9));
    }

    // Reconstruct eligible entries from complete markers and matching bytes only.
    private void activeOnly() throws Exception {
        List<String> ready = new ArrayList<>();
        File[] entries = root.listFiles((dir, name) -> name.endsWith(".commit"));
        require(entries != null);
        for (File marker : entries) {
            String id = marker.getName().replace(".commit", "");
            require(id.equals("active") || id.equals("candidate"));
            byte[] calculated = metadata(id, Files.readAllBytes(file(id + ".mp4").toPath()));
            if (Arrays.equals(Files.readAllBytes(marker.toPath()), calculated) &&
                    Arrays.equals(Files.readAllBytes(file(id + ".json").toPath()), calculated))
                ready.add(id);
        }
        require(ready.equals(Collections.singletonList("active")));
        verify("active.mp4", original);
        verify("active.json", current);
        verify("source.mp4", incoming);
    }

    void recover(String stage) throws Exception {
        activeOnly();
        verify(stage + ".intent", next);
        byte[] bad = incoming.clone();
        bad[0] ^= 1;
        verify("bad.part", bad);
        verify("media.part", Arrays.copyOf(incoming, 65536));
        if (!stage.equals("media")) {
            verify("metadata.part", incoming);
            verify("metadata.json.part", Arrays.copyOf(next, 9));
        }
        if (stage.equals("finalize")) {
            verify("candidate.mp4", incoming);
            verify("candidate.json", next);
            verify("candidate.commit", Arrays.copyOf(next, 9));
        }
        String retry = stage + ".retry.part";
        if (!file(retry).exists()) put(retry, Files.readAllBytes(file("source.mp4").toPath()));
        verify(retry, incoming);
        activeOnly();
    }
}
