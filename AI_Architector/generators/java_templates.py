# -*- coding: utf-8 -*-
"""
Java-шаблони резервних додатків (калькулятор, калькулятор відсотків, лічильник, загальний екран).

Покласти в папку generators/ (поруч із apk_generator.py).

Оформлення: діагональний градієнт замість однотонного фону, біла картка із заокругленнями й тінню,
заокруглені кнопки з ефектом натискання. Кольори беруться з палітри за назвою проєкту (ai/app_design.py).
"""
from ai.app_design import apply_palette, pick_palette

# Спільні допоміжні методи Java (вставляються в кожен шаблон замість __HELPERS__)
HELPERS = r"""    private static final int MATCH = LinearLayout.LayoutParams.MATCH_PARENT;
    private static final int WRAP = LinearLayout.LayoutParams.WRAP_CONTENT;

    private int dp(int value) {
        float density = getResources().getDisplayMetrics().density;
        return (int) (value * density + 0.5f);
    }

    private GradientDrawable rounded(int color, int radiusDp) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(color);
        g.setCornerRadius(dp(radiusDp));
        return g;
    }

    private GradientDrawable pageBackground() {
        return new GradientDrawable(GradientDrawable.Orientation.TL_BR,
                new int[]{Color.parseColor("__TOP__"), Color.parseColor("__BOTTOM__")});
    }

    private android.graphics.drawable.Drawable pressable(int fillColor, int radiusDp) {
        return new android.graphics.drawable.RippleDrawable(
                android.content.res.ColorStateList.valueOf(Color.parseColor("#33000000")),
                rounded(fillColor, radiusDp), rounded(Color.WHITE, radiusDp));
    }

    private LinearLayout makeCard() {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setBackground(rounded(Color.WHITE, 24));
        card.setPadding(dp(20), dp(20), dp(20), dp(20));
        card.setElevation(dp(8));
        return card;
    }

    private Button makeButton(String text, int fillColor, int textColor) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextColor(textColor);
        b.setAllCaps(false);
        b.setBackground(pressable(fillColor, 14));
        b.setOnClickListener(this);
        return b;
    }

    private LinearLayout.LayoutParams params(int width, int height, float weight, int l, int t, int r, int b) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(width, height, weight);
        lp.setMargins(dp(l), dp(t), dp(r), dp(b));
        return lp;
    }
"""

CALC = r"""package __PACKAGE__;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Locale;

public class MainActivity extends Activity implements View.OnClickListener {

    private TextView tvExpr;
    private TextView tvDisplay;

    private String current = "0";
    private double acc = 0;
    private String pendingOp = null;
    private boolean startNew = true;
    private boolean error = false;

__HELPERS__
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(20), dp(16), dp(16));
        root.setBackground(pageBackground());

        TextView title = new TextView(this);
        title.setText("__TITLE__");
        title.setTextSize(20);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.WHITE);
        title.setGravity(Gravity.CENTER);
        root.addView(title, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        LinearLayout displayCard = makeCard();
        displayCard.setPadding(dp(20), dp(14), dp(20), dp(14));

        tvExpr = new TextView(this);
        tvExpr.setTextSize(15);
        tvExpr.setTextColor(Color.parseColor("#64748B"));
        tvExpr.setGravity(Gravity.RIGHT);
        tvExpr.setSingleLine(true);
        displayCard.addView(tvExpr, params(MATCH, WRAP, 0f, 0, 0, 0, 0));

        tvDisplay = new TextView(this);
        tvDisplay.setTextSize(40);
        tvDisplay.setTypeface(Typeface.DEFAULT_BOLD);
        tvDisplay.setTextColor(Color.parseColor("#0F172A"));
        tvDisplay.setGravity(Gravity.RIGHT);
        tvDisplay.setSingleLine(true);
        tvDisplay.setText("0");
        displayCard.addView(tvDisplay, params(MATCH, WRAP, 0f, 0, 0, 0, 0));
        root.addView(displayCard, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        LinearLayout keypad = makeCard();
        keypad.setPadding(dp(10), dp(10), dp(10), dp(10));

        String[][] labels = {
                {"C", "<", "%", "÷"},
                {"7", "8", "9", "×"},
                {"4", "5", "6", "−"},
                {"1", "2", "3", "+"},
                {"±", "0", ".", "="}
        };

        for (int r = 0; r < labels.length; r++) {
            LinearLayout row = new LinearLayout(this);
            row.setOrientation(LinearLayout.HORIZONTAL);
            for (int c = 0; c < labels[r].length; c++) {
                String label = labels[r][c];
                boolean isEquals = label.equals("=");
                boolean isOp = label.equals("+") || label.equals("−")
                        || label.equals("×") || label.equals("÷");
                boolean isFunc = label.equals("C") || label.equals("<")
                        || label.equals("%") || label.equals("±");

                int fill;
                int textColor;
                if (isEquals) {
                    fill = Color.parseColor("__ACCENT__");
                    textColor = Color.WHITE;
                } else if (isOp) {
                    fill = Color.parseColor("__ACCENT_SOFT__");
                    textColor = Color.parseColor("__ACCENT_DARK__");
                } else if (isFunc) {
                    fill = Color.parseColor("#E2E8F0");
                    textColor = Color.parseColor("#334155");
                } else {
                    fill = Color.parseColor("#F1F5F9");
                    textColor = Color.parseColor("#0F172A");
                }

                Button b = makeButton(label, fill, textColor);
                b.setTextSize(22);
                row.addView(b, params(0, MATCH, 1f, 4, 4, 4, 4));
            }
            keypad.addView(row, params(MATCH, 0, 1f, 0, 0, 0, 0));
        }
        root.addView(keypad, params(MATCH, 0, 1f, 0, 0, 0, 0));

        setContentView(root);
    }

    private double parseCurrent() {
        try {
            return Double.parseDouble(current);
        } catch (Exception e) {
            return 0;
        }
    }

    private String format(double v) {
        if (Double.isNaN(v) || Double.isInfinite(v)) {
            return "0";
        }
        if (Math.abs(v) >= 1e15) {
            return String.format(Locale.US, "%.6e", v);
        }
        BigDecimal bd = new BigDecimal(v).setScale(10, RoundingMode.HALF_UP).stripTrailingZeros();
        String s = bd.toPlainString();
        if (s.equals("-0")) {
            s = "0";
        }
        return s;
    }

    private void setError() {
        error = true;
        current = "Помилка";
        pendingOp = null;
        acc = 0;
        startNew = true;
    }

    private void calculate() {
        double b = parseCurrent();
        double result = acc;
        if (pendingOp.equals("+")) {
            result = acc + b;
        } else if (pendingOp.equals("−")) {
            result = acc - b;
        } else if (pendingOp.equals("×")) {
            result = acc * b;
        } else if (pendingOp.equals("÷")) {
            if (b == 0) {
                setError();
                return;
            }
            result = acc / b;
        }
        if (Double.isNaN(result) || Double.isInfinite(result)) {
            setError();
            return;
        }
        acc = result;
        current = format(result);
    }

    private void updateDisplay() {
        tvDisplay.setText(current);
        if (pendingOp != null) {
            tvExpr.setText(format(acc) + " " + pendingOp);
        } else {
            tvExpr.setText("");
        }
    }

    @Override
    public void onClick(View v) {
        String t = ((Button) v).getText().toString();

        if (error && !t.equals("C")) {
            return;
        }

        if (t.length() == 1 && Character.isDigit(t.charAt(0))) {
            if (startNew) {
                current = t;
                startNew = false;
            } else if (current.equals("0")) {
                current = t;
            } else if (current.length() < 15) {
                current = current + t;
            }
        } else if (t.equals(".")) {
            if (startNew) {
                current = "0.";
                startNew = false;
            } else if (!current.contains(".")) {
                current = current + ".";
            }
        } else if (t.equals("C")) {
            current = "0";
            acc = 0;
            pendingOp = null;
            startNew = true;
            error = false;
        } else if (t.equals("<")) {
            if (!startNew && current.length() > 1) {
                current = current.substring(0, current.length() - 1);
                if (current.equals("-")) {
                    current = "0";
                }
            } else {
                current = "0";
                startNew = true;
            }
        } else if (t.equals("±")) {
            if (!current.equals("0")) {
                if (current.startsWith("-")) {
                    current = current.substring(1);
                } else {
                    current = "-" + current;
                }
            }
        } else if (t.equals("%")) {
            current = format(parseCurrent() / 100.0);
            startNew = true;
        } else if (t.equals("=")) {
            if (pendingOp != null) {
                calculate();
                pendingOp = null;
                startNew = true;
            }
        } else {
            if (pendingOp != null && !startNew) {
                calculate();
            } else if (pendingOp == null) {
                acc = parseCurrent();
            }
            if (!error) {
                pendingOp = t;
                startNew = true;
            }
        }

        updateDisplay();
    }
}
"""

INTEREST = r"""package __PACKAGE__;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import java.util.Locale;

public class MainActivity extends Activity implements View.OnClickListener {

    private EditText etPrincipal;
    private EditText etRate;
    private EditText etYears;
    private EditText etPeriods;
    private TextView tvResult;

__HELPERS__
    private TextView createLabel(String text) {
        TextView tv = new TextView(this);
        tv.setText(text);
        tv.setTextSize(13);
        tv.setTextColor(Color.parseColor("#64748B"));
        return tv;
    }

    private EditText createInput(String hint, String defaultValue, boolean decimal) {
        EditText et = new EditText(this);
        et.setHint(hint);
        et.setSingleLine(true);
        et.setTextColor(Color.parseColor("#0F172A"));
        et.setHintTextColor(Color.parseColor("#94A3B8"));
        et.setBackground(rounded(Color.parseColor("#F1F5F9"), 12));
        et.setPadding(dp(14), dp(12), dp(14), dp(12));
        if (decimal) {
            et.setInputType(InputType.TYPE_CLASS_NUMBER | InputType.TYPE_NUMBER_FLAG_DECIMAL);
        } else {
            et.setInputType(InputType.TYPE_CLASS_NUMBER);
        }
        if (defaultValue != null) {
            et.setText(defaultValue);
        }
        return et;
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackground(pageBackground());
        scroll.setFillViewport(true);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(24), dp(16), dp(24));

        TextView title = new TextView(this);
        title.setText("__TITLE__");
        title.setTextSize(24);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.WHITE);
        title.setGravity(Gravity.CENTER);
        root.addView(title, params(MATCH, WRAP, 0f, 0, 0, 0, 2));

        TextView subtitle = new TextView(this);
        subtitle.setText("Калькулятор складних відсотків");
        subtitle.setTextSize(14);
        subtitle.setTextColor(Color.parseColor("#E6FFFFFF"));
        subtitle.setGravity(Gravity.CENTER);
        root.addView(subtitle, params(MATCH, WRAP, 0f, 0, 0, 0, 16));

        LinearLayout card = makeCard();

        card.addView(createLabel("Початкова сума"), params(MATCH, WRAP, 0f, 0, 0, 0, 4));
        etPrincipal = createInput("Наприклад, 10000", "10000", true);
        card.addView(etPrincipal, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        card.addView(createLabel("Річна ставка, %"), params(MATCH, WRAP, 0f, 0, 0, 0, 4));
        etRate = createInput("Наприклад, 12", "12", true);
        card.addView(etRate, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        card.addView(createLabel("Термін, років"), params(MATCH, WRAP, 0f, 0, 0, 0, 4));
        etYears = createInput("Наприклад, 5", "5", true);
        card.addView(etYears, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        card.addView(createLabel("Нарахувань на рік (12 = щомісяця)"), params(MATCH, WRAP, 0f, 0, 0, 0, 4));
        etPeriods = createInput("Наприклад, 12", "12", false);
        card.addView(etPeriods, params(MATCH, WRAP, 0f, 0, 0, 0, 16));

        Button btn = makeButton("Розрахувати", Color.parseColor("__ACCENT__"), Color.WHITE);
        btn.setTextSize(16);
        card.addView(btn, params(MATCH, dp(52), 0f, 0, 0, 0, 0));

        root.addView(card, params(MATCH, WRAP, 0f, 0, 0, 0, 14));

        LinearLayout resultCard = makeCard();
        tvResult = new TextView(this);
        tvResult.setTextSize(16);
        tvResult.setTextColor(Color.parseColor("#0F172A"));
        tvResult.setText("Введіть дані та натисніть «Розрахувати»");
        resultCard.addView(tvResult, params(MATCH, WRAP, 0f, 0, 0, 0, 0));
        root.addView(resultCard, params(MATCH, WRAP, 0f, 0, 0, 0, 0));

        scroll.addView(root, new ScrollView.LayoutParams(
                ScrollView.LayoutParams.MATCH_PARENT,
                ScrollView.LayoutParams.WRAP_CONTENT));

        setContentView(scroll);
    }

    private double parse(EditText et) {
        String s = et.getText().toString().trim().replace(',', '.');
        return Double.parseDouble(s);
    }

    @Override
    public void onClick(View v) {
        try {
            double principal = parse(etPrincipal);
            double rate = parse(etRate);
            double years = parse(etYears);
            int periods = (int) parse(etPeriods);

            if (principal < 0 || rate < 0 || years < 0 || periods < 1) {
                tvResult.setText("Помилка: значення мають бути невід'ємними, а нарахувань — щонайменше 1.");
                return;
            }

            double total = principal * Math.pow(1.0 + (rate / 100.0) / periods, periods * years);
            double profit = total - principal;

            if (Double.isNaN(total) || Double.isInfinite(total)) {
                tvResult.setText("Помилка: надто великі значення.");
                return;
            }

            String text = String.format(Locale.US,
                    "Підсумкова сума: %,.2f\nПрибуток: %,.2f\nЗростання: %.2f%%",
                    total, profit,
                    principal > 0 ? (profit / principal) * 100.0 : 0.0);
            tvResult.setText(text);
        } catch (Exception e) {
            tvResult.setText("Помилка: перевірте, що всі поля заповнені числами.");
        }
    }
}
"""

COUNTER = r"""package __PACKAGE__;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity implements View.OnClickListener {

    private TextView tvCount;
    private Button btnPlus;
    private Button btnMinus;
    private Button btnReset;
    private int count = 0;

__HELPERS__
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setPadding(dp(20), dp(20), dp(20), dp(20));
        root.setBackground(pageBackground());

        LinearLayout card = makeCard();
        card.setGravity(Gravity.CENTER_HORIZONTAL);
        card.setPadding(dp(24), dp(28), dp(24), dp(28));

        TextView title = new TextView(this);
        title.setText("__TITLE__");
        title.setTextSize(22);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.parseColor("__ACCENT_DARK__"));
        title.setGravity(Gravity.CENTER);
        card.addView(title, params(MATCH, WRAP, 0f, 0, 0, 0, 8));

        tvCount = new TextView(this);
        tvCount.setText("0");
        tvCount.setTextSize(80);
        tvCount.setTypeface(Typeface.DEFAULT_BOLD);
        tvCount.setTextColor(Color.parseColor("#0F172A"));
        tvCount.setGravity(Gravity.CENTER);
        card.addView(tvCount, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);

        btnMinus = makeButton("−1", Color.parseColor("__ACCENT_SOFT__"), Color.parseColor("__ACCENT_DARK__"));
        btnMinus.setTextSize(24);
        row.addView(btnMinus, params(0, dp(64), 1f, 0, 0, 6, 0));

        btnPlus = makeButton("+1", Color.parseColor("__ACCENT__"), Color.WHITE);
        btnPlus.setTextSize(24);
        row.addView(btnPlus, params(0, dp(64), 1f, 6, 0, 0, 0));

        card.addView(row, params(MATCH, WRAP, 0f, 0, 0, 0, 12));

        btnReset = makeButton("Скинути", Color.parseColor("#F1F5F9"), Color.parseColor("#475569"));
        btnReset.setTextSize(16);
        card.addView(btnReset, params(MATCH, dp(48), 0f, 0, 0, 0, 0));

        root.addView(card, params(MATCH, WRAP, 0f, 0, 0, 0, 0));
        setContentView(root);
    }

    @Override
    public void onClick(View v) {
        if (v == btnPlus) {
            count++;
        } else if (v == btnMinus) {
            count--;
        } else if (v == btnReset) {
            count = 0;
        }
        tvCount.setText(String.valueOf(count));
    }
}
"""

PLAIN = r"""package __PACKAGE__;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity implements View.OnClickListener {

__HELPERS__
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER);
        root.setPadding(dp(24), dp(24), dp(24), dp(24));
        root.setBackground(pageBackground());

        LinearLayout card = makeCard();
        card.setGravity(Gravity.CENTER_HORIZONTAL);
        card.setPadding(dp(24), dp(32), dp(24), dp(32));

        View bar = new View(this);
        bar.setBackground(rounded(Color.parseColor("__ACCENT__"), 3));
        card.addView(bar, params(dp(56), dp(6), 0f, 0, 0, 0, 20));

        TextView title = new TextView(this);
        title.setText("__TITLE__");
        title.setTextSize(26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.parseColor("__ACCENT_DARK__"));
        title.setGravity(Gravity.CENTER);
        card.addView(title, params(MATCH, WRAP, 0f, 0, 0, 0, 10));

        TextView desc = new TextView(this);
        desc.setText("Опис: __DESC__");
        desc.setTextSize(15);
        desc.setTextColor(Color.parseColor("#64748B"));
        desc.setGravity(Gravity.CENTER);
        card.addView(desc, params(MATCH, WRAP, 0f, 0, 0, 0, 0));

        root.addView(card, params(MATCH, WRAP, 0f, 0, 0, 0, 0));
        setContentView(root);
    }

    @Override
    public void onClick(View v) {
    }
}
"""

TEMPLATES = {"calc": CALC, "interest": INTEREST, "counter": COUNTER, "plain": PLAIN}


def build_template(kind, project_name, package_name, title, desc):
    """Повертає готовий текст MainActivity.java для обраного шаблону з палітрою за назвою проєкту."""
    template = TEMPLATES.get(kind, PLAIN)
    code = template.replace("__HELPERS__", HELPERS)
    code = apply_palette(code, pick_palette(project_name))
    return (code.replace("__PACKAGE__", package_name)
                .replace("__TITLE__", title)
                .replace("__DESC__", desc))