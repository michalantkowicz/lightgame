package com.mantkowicz.light.quest;

import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.math.RandomXS128;
import com.badlogic.gdx.utils.JsonReader;
import com.mantkowicz.light.resources.Language;
import com.mantkowicz.light.util.Dice;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * What the player says when its face is tapped: the help of the quest going on ({@link Dialog#getHelp}), else (or when
 * it has none) one of the tips about the game, {@code dialogs/en/tips.json}: a list of texts in each {@link Language}.
 */
public class Advice {
    private final QuestJournal journal;
    /** Its own dice: a tap doesn't change what the animals do next. */
    private final RandomXS128 dice = Dice.copyOfTheGames();
    private String lastTip;

    public Advice(QuestJournal journal) {
        this.journal = journal;
    }

    /** What to say now; a tip is never the same twice in a row. */
    public String next() {
        QuestRun run = journal.getActive();
        // a quest without talks has no file
        if (run != null && run.getQuest().hasDialog()) {
            String help = Dialog.of(run.getQuest().getName(), Language.getCurrent()).getHelp();
            if (!help.isEmpty()) {
                return help;
            }
        }
        List<String> tips = tips(Language.getCurrent());
        tips.remove(lastTip);
        lastTip = tips.get(dice.nextInt(tips.size()));
        return lastTip;
    }

    static List<String> tips(Language language) {
        return new ArrayList<>(Arrays.asList(new JsonReader()
                .parse(Gdx.files.internal("dialogs/" + language.getFolder() + "/tips.json")).asStringArray()));
    }
}
