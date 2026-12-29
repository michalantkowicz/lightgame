package com.mantkowicz.light.quest;

import java.util.ArrayList;
import java.util.List;

/** A quest going on: where it is in its steps, what it waits for now (a thing or a talk), how much time
 * is left (it stands still for a talk). */
public class QuestRun {
    private final Quest quest;
    private final CreatureQuests owner;
    private final List<QuestStep> steps;
    private final float timeLimit;
    private float timeLeft;
    private int next;
    private Thing waitingFor;
    private String talk;
    /** What it gave since asked last ({@link #takeRewards}). */
    private final List<Thing> rewards = new ArrayList<>();

    QuestRun(Quest quest, CreatureQuests owner) {
        this.quest = quest;
        this.owner = owner;
        this.steps = quest.getSteps();
        this.timeLimit = quest.getTimeLimit();
        this.timeLeft = timeLimit;
        advance();
    }

    /** On to the next thing to wait for or talk about, what it gives collected. */
    void advance() {
        waitingFor = null;
        talk = null;
        while (next < steps.size()) {
            QuestStep step = steps.get(next++);
            if (step instanceof QuestStep.WaitFor waitFor) {
                waitingFor = waitFor.getThing();
                return;
            }
            if (step instanceof QuestStep.Talk next) {
                talk = next.getLine();
                return;
            }
            if (step instanceof QuestStep.Give give) {
                rewards.add(give.getThing());
            }
        }
    }

    void tick(float delta) {
        if (talk == null) {
            timeLeft = Math.max(0, timeLeft - delta);
        }
    }

    boolean isFinished() {
        return waitingFor == null && talk == null;
    }

    List<Thing> takeRewards() {
        List<Thing> taken = new ArrayList<>(rewards);
        rewards.clear();
        return taken;
    }

    public Quest getQuest() {
        return quest;
    }

    /** The animal whose quest it is (its quests, which go with it through doors). */
    public CreatureQuests getOwner() {
        return owner;
    }

    /** The line of the quest's {@link Dialog} the talk it waits for begins with, or null. */
    public String getTalk() {
        return talk;
    }

    /** What it waits for now, or null (once done, or while it waits for a talk). */
    public Thing getWaitingFor() {
        return waitingFor;
    }

    public float getTimeLeft() {
        return timeLeft;
    }

    /** How much of its time is left: 1 at its start, 0 when it runs out. */
    public float getTimeFraction() {
        return timeLimit <= 0 ? 0 : timeLeft / timeLimit;
    }
}
