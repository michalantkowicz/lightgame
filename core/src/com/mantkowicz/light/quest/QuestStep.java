package com.mantkowicz.light.quest;

/** One step of a quest's {@link Quest#run()}: a talk, waiting for something, giving something. */
public abstract class QuestStep {
    private QuestStep() {
    }

    /** The animal and the player talk, beginning with this line of the quest's {@link Dialog}. */
    public static final class Talk extends QuestStep {
        private final String line;

        Talk(String line) {
            this.line = line;
        }

        public String getLine() {
            return line;
        }
    }

    /** It waits until the player gives it something of this kind. */
    public static final class WaitFor extends QuestStep {
        private final Thing thing;

        WaitFor(Thing thing) {
            this.thing = thing;
        }

        public Thing getThing() {
            return thing;
        }
    }

    /** It gives the player something of this kind (it lands next to it). */
    public static final class Give extends QuestStep {
        private final Thing thing;

        Give(Thing thing) {
            this.thing = thing;
        }

        public Thing getThing() {
            return thing;
        }
    }
}
