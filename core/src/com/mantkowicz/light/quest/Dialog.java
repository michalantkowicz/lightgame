package com.mantkowicz.light.quest;

import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.files.FileHandle;
import com.badlogic.gdx.utils.JsonReader;
import com.badlogic.gdx.utils.JsonValue;
import com.mantkowicz.light.resources.Language;
import com.mantkowicz.light.resources.UiImage;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * What an animal and the player say in a quest: one file per language and quest, {@code dialogs/en/giveMilk.json}. It
 * holds the animal's lines by name; a quest's {@link Quest#dialog} names the one its talk begins with. To each line the
 * player has one answer or two; an answer leads to the {@code next} line, or ends the talk when it has none, and with
 * {@code refuse: true} the quest too. So the player always has the last word.
 * <pre>{@code
 * {
 *   help: "Find a pumpkin {pumpkin} for the cow."
 *   ask: {
 *     reaction: surprised
 *     say: "Could you bring me a pumpkin? {pumpkin}"
 *     answers: [
 *       { text: "Okay!" }
 *       { text: "Not now", next: bye }
 *     ]
 *   }
 *   bye: {
 *     say: "Come back soon!"
 *     answers: [{ text: "Bye bye!", refuse: true }]
 *   }
 * }
 * }</pre>
 * {@code help} (may be left out) is what the player says when its face is tapped while the quest goes on ({@link Advice}).
 * A line's {@code reaction} (may be left out) is what the player's face does, over and over, until the player answers:
 * a TEEMO_ animation of {@link UiImage}, e.g. "surprised", "love", "happy", "cheer", "angry".
 * A {@link Thing}'s name in braces is drawn as its picture, an emoji's between colons ({@code :heart:}) as that emoji.
 * A {@link Language} has its own files, so its talks may go another way than the others' (e.g. shorter ones in pictures).
 */
public final class Dialog {
    /**
     * What the animal says, and what the player can answer.
     *
     * @param reaction what the player's face does meanwhile, or null: nothing special
     */
    public record Line(String say, UiImage reaction, List<Answer> answers) {
    }

    /**
     * @param next   the line it leads to, or null: it ends the talk
     * @param refuse the player doesn't want the quest
     */
    public record Answer(String text, String next, boolean refuse) {
    }

    private static final String HELP = "help";

    private final String file;
    private final String help;
    private final Map<String, Line> lines = new HashMap<>();

    private Dialog(FileHandle file) {
        this.file = file.path();
        JsonValue root = new JsonReader().parse(file);
        help = root.getString(HELP, "");
        for (JsonValue line = root.child; line != null; line = line.next) {
            if (HELP.equals(line.name)) {
                continue;
            }
            List<Answer> answers = new ArrayList<>();
            for (JsonValue answer = line.get("answers").child; answer != null; answer = answer.next) {
                answers.add(new Answer(answer.getString("text"), answer.getString("next", null),
                        answer.getBoolean("refuse", false)));
            }
            lines.put(line.name, new Line(line.getString("say"), reactionIn(line), answers));
        }
    }

    private static UiImage reactionIn(JsonValue line) {
        String reaction = line.getString("reaction", null);
        return reaction == null ? null : UiImage.reaction(reaction);
    }

    /** What to do in the quest, or "". */
    public String getHelp() {
        return help;
    }

    /** What is said in the quest with this name. */
    public static Dialog of(String quest, Language language) {
        return new Dialog(Gdx.files.internal("dialogs/" + language.getFolder() + "/" + quest + ".json"));
    }

    /**
     * @throws IllegalArgumentException when there is no such line
     */
    public Line getLine(String name) {
        Line line = lines.get(name);
        if (line == null) {
            throw new IllegalArgumentException("No line '" + name + "' in " + file);
        }
        return line;
    }
}
