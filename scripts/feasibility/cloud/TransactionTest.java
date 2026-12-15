package local.tdc.storage;

import java.io.*;
import java.nio.file.Files;
import java.util.*;

public final class TransactionTest {
    public static void main(String[] args) throws Exception {
        File root = new File(args[0], "library");
        byte[] original = Files.readAllBytes(new File(args[0], "night.mp4").toPath());
        byte[] incoming = Files.readAllBytes(new File(args[0], "bay.mp4").toPath());
        UUID id = UUID.randomUUID();
        byte[] record = Snapshot.encode(id, original);
        Transaction.require(Snapshot.recover(record, original).equals(id));
        for (byte[] invalid : new byte[][]{Snapshot.encode(id, incoming),
                Arrays.copyOf(record, record.length - 1),
                new String(record, "UTF-8").replace("version\":1", "version\":2").getBytes("UTF-8")}) {
            try {
                Snapshot.recover(invalid, original);
                throw new AssertionError("accepted wrong metadata");
            } catch (IOException expected) { /* closed */ }
        }
        System.out.println("PASS synthetic ID reconstruction and rejection of stale, torn and unknown snapshots");
        new Transaction(root, original, incoming).initialize();
        for (String stage : Transaction.STAGES) {
            List<String> phases = new ArrayList<>();
            Transaction tx = new Transaction(root, original, incoming, phases::add);
            try (FileOutputStream stream = tx.interrupt(stage)) {
                Transaction.require(stream.getFD().valid() && phases.contains("intent_verify")
                    && phases.get(phases.size() - 1).equals("stage_synced")
                    && stream.getChannel().size() == (stage.equals("media") ? 65536 : 9));
            }
            phases.clear();
            try {
                tx.interrupt(stage).close();
                throw new AssertionError("overwrote interrupted transaction");
            } catch (IOException expected) {
                Transaction.require(phases.equals(Collections.singletonList("intent_create")));
            }
            for (int pass = 0; pass < 2; pass++)
                new Transaction(root, original, incoming).recover(stage);
            System.out.println("PASS host replay twice at " + stage);
        }
        // Corrupt only disposable host fixtures and require a closed recovery path.
        for (String file : new String[]{"active.mp4", "active.json", "candidate.commit",
                                        "finalize.retry.part", "metadata.json.part"}) {
            File target = new File(root, file);
            byte[] saved = Files.readAllBytes(target.toPath());
            Files.write(target.toPath(), file.equals("candidate.commit")
                ? Transaction.metadata("candidate", incoming) : Arrays.copyOf(saved, saved.length - 1));
            try {
                new Transaction(root, original, incoming).recover("finalize");
                throw new AssertionError("accepted unexpected " + file);
            } catch (IOException expected) {
                System.out.println("PASS rejected unexpected " + file);
            }
            Files.write(target.toPath(), saved);
        }
    }
}
