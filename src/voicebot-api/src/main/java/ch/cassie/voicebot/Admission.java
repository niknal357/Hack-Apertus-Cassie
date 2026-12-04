package ch.cassie.voicebot;

import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * How many calls are open, in all and per client address, and whether one more may start. A call that is let in
 * holds a {@link Ticket}; giving it back more than once counts once.
 */
final class Admission {

    private final int maxCalls;
    private final int maxPerClient;
    private final Map<String, Integer> perClient = new HashMap<>();
    private int open;

    /** Limits of 0 or less are off. */
    Admission(int maxCalls, int maxPerClient) {
        this.maxCalls = maxCalls;
        this.maxPerClient = maxPerClient;
    }

    /** A ticket for one more call of this client, or null when that would go over a limit. */
    synchronized Ticket admit(String client) {
        int theirs = perClient.getOrDefault(client, 0);
        if ((maxCalls > 0 && open >= maxCalls) || (maxPerClient > 0 && theirs >= maxPerClient)) {
            return null;
        }
        open++;
        perClient.put(client, theirs + 1);
        return new Ticket(client);
    }

    synchronized int open() {
        return open;
    }

    synchronized int open(String client) {
        return perClient.getOrDefault(client, 0);
    }

    private synchronized void release(String client) {
        open--;
        int left = perClient.getOrDefault(client, 0) - 1;
        if (left > 0) {
            perClient.put(client, left);
        } else {
            perClient.remove(client);
        }
    }

    /** One admitted call's place. */
    final class Ticket {

        private final String client;
        private final AtomicBoolean released = new AtomicBoolean();

        private Ticket(String client) {
            this.client = client;
        }

        /** Frees the place; only the first call does anything. */
        void release() {
            if (released.compareAndSet(false, true)) {
                Admission.this.release(client);
            }
        }
    }
}
