package com.mantkowicz.light.ui.hud;

import com.badlogic.gdx.scenes.scene2d.Group;
import com.badlogic.gdx.scenes.scene2d.InputEvent;
import com.badlogic.gdx.scenes.scene2d.InputListener;
import com.badlogic.gdx.scenes.scene2d.Touchable;
import com.badlogic.gdx.scenes.scene2d.ui.ButtonGroup;
import com.badlogic.gdx.scenes.scene2d.ui.Container;
import com.badlogic.gdx.scenes.scene2d.ui.Image;
import com.badlogic.gdx.scenes.scene2d.ui.ImageButton;
import com.badlogic.gdx.scenes.scene2d.ui.Label;
import com.badlogic.gdx.scenes.scene2d.ui.Table;
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener;
import com.mantkowicz.light.resources.Language;
import com.mantkowicz.light.resources.ResourcesService;
import com.mantkowicz.light.resources.UiImage;
import com.mantkowicz.light.ui.UiStyle;

import java.util.EnumMap;
import java.util.Map;

/**
 * The settings window: one panel on the dimmed screen, everything at once, a big check mark to close. For now
 * it holds the {@link Language} of the talks (docs/hud-design.md: age, music and sounds come later).
 */
public class SettingsPanel extends Group {
    private static final float WIDTH = 560, HEIGHT = 640;
    private static final float LANGUAGE_SIZE = 144, LANGUAGE_GAP = 16;
    private final ImageButton close;
    private final Map<Language, ImageButton> languages = new EnumMap<>(Language.class);

    public SettingsPanel(ResourcesService resources, float screenWidth, float screenHeight) {
        setSize(screenWidth, screenHeight);
        Image dim = new Image(resources.getDrawable("black.png"));
        dim.setSize(screenWidth, screenHeight);
        dim.getColor().a = 0.55f;
        dim.setTouchable(Touchable.enabled);
        addActor(dim);

        Table content = new Table();
        content.add(new Label("SETTINGS", new Label.LabelStyle(resources.getFont(), UiStyle.TEXT))).padTop(40).row();
        content.add(languages(resources)).expandY().row();
        close = new ImageButton(UiStyle.image(resources, UiImage.CHECK_BUTTON));
        close.addListener(new ClickListener() {
            @Override
            public void clicked(InputEvent event, float x, float y) {
                remove();
            }
        });
        content.add(close).padBottom(40);

        Container<Table> window = new Container<>(content);
        window.setBackground(UiStyle.stretching(resources, UiImage.PANEL));
        window.fill();
        window.setBounds((screenWidth - WIDTH) / 2f, (screenHeight - HEIGHT) / 2f, WIDTH, HEIGHT);
        window.setTouchable(Touchable.enabled);
        addActor(window);

        // a tap anywhere on it (the dimmed screen, the window) is taken: the map under it doesn't get it
        addListener(new InputListener() {
            @Override
            public boolean touchDown(InputEvent event, float x, float y, int pointer, int button) {
                return true;
            }
        });
    }

    /** A button for each language, the chosen one marked. */
    private Table languages(ResourcesService resources) {
        Table row = new Table();
        ButtonGroup<ImageButton> group = new ButtonGroup<>(); // one is always chosen
        for (Language language : Language.values()) {
            ImageButton.ImageButtonStyle style = new ImageButton.ImageButtonStyle();
            style.up = UiStyle.stretching(resources, UiImage.SLOT);
            style.checked = UiStyle.stretching(resources, UiImage.SLOT_CHOSEN);
            style.imageUp = UiStyle.image(resources, language.getPicture());
            ImageButton button = new ImageButton(style);
            group.add(button);
            button.setChecked(language == Language.getCurrent());
            button.addListener(new ClickListener() {
                @Override
                public void clicked(InputEvent event, float x, float y) {
                    Language.use(language);
                }
            });
            row.add(button).size(LANGUAGE_SIZE).pad(0, LANGUAGE_GAP / 2, 0, LANGUAGE_GAP / 2);
            languages.put(language, button);
        }
        return row;
    }

    /** Over the buttons over the animals, too. */
    @Override
    public void act(float delta) {
        super.act(delta);
        if (getParent() != null) {
            getParent().toFront();
        }
    }

    /** The button that chooses the language. */
    public ImageButton getLanguageButton(Language language) {
        return languages.get(language);
    }

    /** The check mark that closes the window. */
    public ImageButton getCloseButton() {
        return close;
    }
}
