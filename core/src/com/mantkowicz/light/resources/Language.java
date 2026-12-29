package com.mantkowicz.light.resources;

import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.Preferences;

import java.util.Locale;

/**
 * What the animals talk in (android/assets/dialogs has a folder for each), chosen in the settings and remembered on the
 * device. Until it is chosen: Polish on a Polish device, else English.
 */
public enum Language {
    ENGLISH("en", UiImage.FLAG_UK),
    POLISH("pl", UiImage.FLAG_POLAND),
    /** Pictures only, for those who can't read. */
    PICTURES("pictures", UiImage.EMOJI_SMILE);

    private static final String PREFERENCES = "lightgame", KEY = "language";
    private static Language current;

    private final String folder;
    private final UiImage picture;

    Language(String folder, UiImage picture) {
        this.folder = folder;
        this.picture = picture;
    }

    /** Its folder in android/assets/dialogs. */
    public String getFolder() {
        return folder;
    }

    /** What it is chosen by in the settings. */
    public UiImage getPicture() {
        return picture;
    }

    public static Language getCurrent() {
        if (current == null) {
            String device = Locale.getDefault().getLanguage();
            String chosen = Gdx.app.getPreferences(PREFERENCES).getString(KEY, device);
            current = ENGLISH;
            for (Language language : values()) {
                if (language.folder.equals(chosen)) {
                    current = language;
                }
            }
        }
        return current;
    }

    /** From now on, also after the game is started again. */
    public static void use(Language language) {
        current = language;
        Preferences preferences = Gdx.app.getPreferences(PREFERENCES);
        preferences.putString(KEY, language.folder);
        preferences.flush();
    }
}
