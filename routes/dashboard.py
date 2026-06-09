from flask import Blueprint, render_template, request, redirect, url_for, flash, g, jsonify, session
from routes.auth import login_required
from models.expense import ExpenseModel
from models.income import IncomeModel
from models.profile import ProfileModel
from datetime import datetime
import os
import json
import urllib.request

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def view_dashboard():
    """Renders the dashboard with summary statistics, filters, and charts."""
    user_id = g.user['id']
    
    # Get filters
    category_filter = request.args.get('category', '').strip() or None
    start_date = request.args.get('start_date', '').strip() or None
    end_date = request.args.get('end_date', '').strip() or None
    search_query = request.args.get('search', '').strip() or None
    
    # Fetch expenses and income
    expenses = ExpenseModel.get_expenses_by_user(
        user_id,
        category=category_filter,
        start_date=start_date,
        end_date=end_date,
        search_query=search_query
    )
    
    incomes = IncomeModel.get_income_by_user(user_id)
    
    # Calculate overall aggregates
    total_income = IncomeModel.get_total_income(user_id)
    total_expenses = ExpenseModel.get_total_expenses(user_id)
    balance = total_income - total_expenses
    
    # Apply filters to income to keep transaction list consistent
    filtered_incomes = []
    for inc in incomes:
        if start_date and inc['date'] < start_date:
            continue
        if end_date and inc['date'] > end_date:
            continue
        if search_query and (search_query.lower() not in inc['source'].lower() and 'income' not in search_query.lower()):
            continue
        if category_filter and category_filter != 'Income':
            continue
        filtered_incomes.append(inc)

    # Merge expenses and incomes into a unified list
    transactions = []
    for exp in expenses:
        transactions.append({
            'id': exp['id'],
            'type': 'expense',
            'amount': exp['amount'],
            'category': exp['category'],
            'description': exp['description'],
            'date': exp['date']
        })
        
    for inc in filtered_incomes:
        transactions.append({
            'id': inc['id'],
            'type': 'income',
            'amount': inc['amount'],
            'category': 'Income',
            'description': inc['source'],
            'date': inc['date']
        })
        
    # Sort merged transactions by date descending, then id descending
    transactions.sort(key=lambda x: (x['date'], x['id']), reverse=True)
    
    # Retrieve analytics data for Chart.js
    category_breakdown = ExpenseModel.get_category_breakdown(user_id)
    monthly_breakdown = ExpenseModel.get_monthly_breakdown(user_id)
    income_monthly_breakdown = IncomeModel.get_monthly_breakdown(user_id)
    
    total_savings = total_income - total_expenses
    savings_rate = (total_savings / total_income * 100) if total_income > 0 else 0
    current_date = datetime.now().strftime('%Y-%m-%d')
    
    profile = ProfileModel.get_profile(user_id)
    
    categories = ['Food', 'Travel', 'Shopping', 'Bills', 'Entertainment', 'Health', 'Education']
    
    return render_template(
        'dashboard.html',
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        total_savings=total_savings,
        savings_rate=savings_rate,
        transactions=transactions,
        categories=categories,
        category_breakdown=category_breakdown,
        monthly_breakdown=monthly_breakdown,
        income_monthly_breakdown=income_monthly_breakdown,
        current_date=current_date,
        profile=profile,
        selected_category=category_filter,
        selected_start_date=start_date,
        selected_end_date=end_date,
        search_query=search_query
    )

@dashboard_bp.route('/add-expense', methods=['POST'])
@login_required
def add_expense():
    """Adds a new expense."""
    amount = request.form.get('amount')
    category = request.form.get('category')
    description = request.form.get('description', '')
    date = request.form.get('date')
    
    if not amount or not category or not date:
        flash("Amount, Category, and Date are required.", "error")
        return redirect(url_for('dashboard.view_dashboard'))
        
    try:
        ExpenseModel.add_expense(g.user['id'], amount, category, description, date)
        flash("Expense added successfully!", "success")
    except ValueError:
        flash("Invalid amount value entered.", "error")
    except Exception as e:
        flash(f"Error adding expense: {e}", "error")
        
    return redirect(url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/api/expense/<int:id>', methods=['GET'])
@login_required
def get_expense_api(id):
    """API endpoint to get an expense by ID for modal pre-population."""
    expense = ExpenseModel.get_expense_by_id(id, g.user['id'])
    if not expense:
        return jsonify({'error': 'Expense not found'}), 404
    return jsonify({
        'id': expense['id'],
        'amount': expense['amount'],
        'category': expense['category'],
        'description': expense['description'],
        'date': expense['date']
    })

@dashboard_bp.route('/edit-expense/<int:id>', methods=['POST'])
@login_required
def edit_expense(id):
    """Updates an existing expense."""
    amount = request.form.get('amount')
    category = request.form.get('category')
    description = request.form.get('description', '')
    date = request.form.get('date')
    
    if not amount or not category or not date:
        flash("Amount, Category, and Date are required.", "error")
        return redirect(url_for('dashboard.view_dashboard'))
        
    try:
        ExpenseModel.update_expense(id, g.user['id'], amount, category, description, date)
        flash("Expense updated successfully!", "success")
    except ValueError:
        flash("Invalid amount value entered.", "error")
    except Exception as e:
        flash(f"Error updating expense: {e}", "error")
        
    return redirect(url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/delete-expense/<int:id>', methods=['POST'])
@login_required
def delete_expense(id):
    """Deletes an expense."""
    try:
        ExpenseModel.delete_expense(id, g.user['id'])
        flash("Expense deleted successfully.", "success")
    except Exception as e:
        flash(f"Error deleting expense: {e}", "error")
        
    return redirect(url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/add-income', methods=['POST'])
@login_required
def add_income():
    """Adds a new income."""
    amount = request.form.get('amount')
    source = request.form.get('source')
    date = request.form.get('date')
    
    if not amount or not source or not date:
        flash("Amount, Source, and Date are required.", "error")
        return redirect(url_for('dashboard.view_dashboard'))
        
    try:
        IncomeModel.add_income(g.user['id'], amount, source, date)
        flash("Income added successfully!", "success")
    except ValueError:
        flash("Invalid amount value entered.", "error")
    except Exception as e:
        flash(f"Error adding income: {e}", "error")
        
    return redirect(url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/api/income/<int:id>', methods=['GET'])
@login_required
def get_income_api(id):
    """API endpoint to get income details for modal editing."""
    income = IncomeModel.get_income_by_id(id, g.user['id'])
    if not income:
        return jsonify({'error': 'Income record not found'}), 404
    return jsonify({
        'id': income['id'],
        'amount': income['amount'],
        'source': income['source'],
        'date': income['date']
    })

@dashboard_bp.route('/edit-income/<int:id>', methods=['POST'])
@login_required
def edit_income(id):
    """Updates an existing income record."""
    amount = request.form.get('amount')
    source = request.form.get('source')
    date = request.form.get('date')
    
    if not amount or not source or not date:
        flash("Amount, Source, and Date are required.", "error")
        return redirect(url_for('dashboard.view_dashboard'))
        
    try:
        IncomeModel.update_income(id, g.user['id'], amount, source, date)
        flash("Income record updated successfully!", "success")
    except ValueError:
        flash("Invalid amount value entered.", "error")
    except Exception as e:
        flash(f"Error updating income: {e}", "error")
        
    return redirect(url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/delete-income/<int:id>', methods=['POST'])
@login_required
def delete_income(id):
    """Deletes an income record."""
    try:
        IncomeModel.delete_income(id, g.user['id'])
        flash("Income record deleted successfully.", "success")
    except Exception as e:
        flash(f"Error deleting income: {e}", "error")
        
    return redirect(url_for('dashboard.view_dashboard'))

@dashboard_bp.route('/api/data')
@login_required
def get_chart_data():
    """Returns JSON representation of transactions and aggregated chart summaries."""
    user_id = g.user['id']
    category_breakdown = ExpenseModel.get_category_breakdown(user_id)
    monthly_breakdown = ExpenseModel.get_monthly_breakdown(user_id)
    total_income = IncomeModel.get_total_income(user_id)
    total_expenses = ExpenseModel.get_total_expenses(user_id)
    
    return jsonify({
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': total_income - total_expenses,
        'category_breakdown': category_breakdown,
        'monthly_breakdown': monthly_breakdown
    })

@dashboard_bp.route('/api/ai-advice', methods=['POST'])
@login_required
def get_ai_advice():
    """Generates personalized financial advice using Gemini API or rule-based expert fallback."""
    user_id = g.user['id']
    data = request.get_json() or {}
    user_query = data.get('query', '').strip()
    user_api_key = data.get('api_key', '').strip() or session.get('gemini_api_key', '')
    
    if not user_query:
        return jsonify({'error': 'Query is required'}), 400
        
    # Gather user's data for context
    total_income = IncomeModel.get_total_income(user_id)
    total_expenses = ExpenseModel.get_total_expenses(user_id)
    balance = total_income - total_expenses
    category_breakdown = ExpenseModel.get_category_breakdown(user_id)
    monthly_breakdown = ExpenseModel.get_monthly_breakdown(user_id)
    income_monthly_breakdown = IncomeModel.get_monthly_breakdown(user_id)
    profile = ProfileModel.get_profile(user_id)
    
    # Savings metrics
    savings_rate = (balance / total_income * 100) if total_income > 0 else 0
    
    # Planner parameters sent from frontend
    plan_income = data.get('plan_income')
    plan_target = data.get('plan_target')
    plan_target_type = data.get('plan_target_type', 'percent')
    
    plan_info = None
    if plan_income is not None and plan_target is not None:
        try:
            p_income = float(plan_income)
            p_target = float(plan_target)
            if plan_target_type == 'percent':
                t_savings = p_income * p_target / 100.0
            else:
                t_savings = p_target
            a_expenses = max(0.0, p_income - t_savings)
            plan_info = {
                'income': p_income,
                'target_savings': t_savings,
                'target_pct': p_target,
                'target_type': plan_target_type,
                'allowed_expenses': a_expenses
            }
        except ValueError:
            pass

    # Try using configured API key: 1. user_api_key (entered in UI) 2. environment variable GEMINI_API_KEY
    api_key = user_api_key or os.environ.get('GEMINI_API_KEY', '')
    
    if api_key:
        try:
            # Build planner context string if available
            planner_context = ""
            if plan_info:
                planner_context = (
                    f"Active Savings Planner Settings:\n"
                    f"- Planned Monthly Income: ₹{plan_info['income']:,.2f}\n"
                    f"- Target Monthly Savings Goal: ₹{plan_info['target_savings']:,.2f} ({plan_info['target_pct']}% of income)\n"
                    f"- Allowed Monthly Spend: ₹{plan_info['allowed_expenses']:,.2f}\n\n"
                )

            # Build prompt
            prompt = (
                "You are an expert personal financial advisor and counselor. "
                "Analyze the user's financial profile and answer their question. "
                "Keep your response concise (under 250 words), practical, and direct. "
                "Use bullet points and bold formatting for readability. Do not output HTML tags; use standard markdown.\n\n"
                f"User Profile:\n"
                f"- Name: {g.user['username']}\n"
                f"- Income Source: {profile['income_source']}\n"
                f"- Budget Type: {profile['income_type'].capitalize()} ({profile['dependents']} dependents)\n"
                f"- Total Income: ₹{total_income:,.2f}\n"
                f"- Total Expenses: ₹{total_expenses:,.2f}\n"
                f"- Net Savings: ₹{balance:,.2f}\n"
                f"- Savings Rate: {savings_rate:.1f}%\n"
                f"- Category Breakdown: {json.dumps(category_breakdown)}\n"
                f"- Monthly Expense Trend (last 12 months): {json.dumps(monthly_breakdown)}\n"
                f"- Monthly Income Trend (last 12 months): {json.dumps(income_monthly_breakdown)}\n\n"
                f"{planner_context}"
                f"User Question: \"{user_query}\"\n\n"
                "Personalized Financial Advice:"
            )
            
            # Send API request to Gemini API
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }]
            }
            req_data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                url, 
                data=req_data, 
                headers={'Content-Type': 'application/json'}
            )
            
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = response.read().decode('utf-8')
                res_json = json.loads(res_body)
                
                # Extract response text
                text_content = res_json['candidates'][0]['content']['parts'][0]['text']
                
                # Save API key in session if it successfully works
                if user_api_key:
                    session['gemini_api_key'] = user_api_key
                    
                return jsonify({'advice': text_content, 'source': 'gemini_api'})
                
        except Exception as e:
            print(f"Gemini API Error: {e}")
            # Fall back to expert system if API call fails
            pass
            
    # Expert System Fallback Logic (Rule-based financial adviser)
    advice_text = get_expert_fallback_advice(
        username=g.user['username'],
        query=user_query,
        income=total_income,
        expenses=total_expenses,
        savings=balance,
        savings_rate=savings_rate,
        categories=category_breakdown,
        monthly_expenses=monthly_breakdown,
        profile=profile,
        plan_info=plan_info
    )
    
    return jsonify({
        'advice': advice_text, 
        'source': 'expert_fallback',
        'no_key_warning': not api_key
    })

def get_expert_fallback_advice(username, query, income, expenses, savings, savings_rate, categories, monthly_expenses, profile, plan_info=None):
    """Fallback rule-based intelligence that responds to standard financial questions based on user data."""
    query_lower = query.lower()
    
    # Standard greetings
    if any(greet in query_lower for greet in ['hi', 'hello', 'hey', 'greetings']):
        return (
            f"Hello **{username}**! I am your ExpenseWise AI Adviser.\n\n"
            f"I have reviewed your **{profile['income_type'].capitalize()}** ledger (Income Source: **{profile['income_source']}**). Currently, you have an income of **₹{income:,.2f}**, expenses of **₹{expenses:,.2f}**, "
            f"and you've saved **₹{savings:,.2f}** (a **{savings_rate:.1f}%** savings rate).\n\n"
            "How can I help you make smart financial decisions today? You can select a preset prompt below or ask me a custom question."
        )
        
    # 1. Budget analysis query (e.g. "analyze", "budget", "health")
    if any(k in query_lower for k in ['analyze', 'budget', 'health', 'feedback', 'status']):
        # Needs: Bills, Health, Education
        # Wants: Food, Travel, Shopping, Entertainment
        needs_total = sum(categories.get(cat, 0.0) for cat in ['Bills', 'Health', 'Education'])
        wants_total = sum(categories.get(cat, 0.0) for cat in ['Food', 'Travel', 'Shopping', 'Entertainment'])
        
        needs_pct = (needs_total / income * 100) if income > 0 else 0
        wants_pct = (wants_total / income * 100) if income > 0 else 0
        savings_pct = savings_rate
        
        advice = (
            f"### Financial Budget Analysis for **{username}**\n\n"
            f"Comparing your allocations to the popular **50/30/20 Rule**:\n\n"
            f"- **Needs** (Bills, Health, Education): Current: **{needs_pct:.1f}%** of income (Target: 50%)\n"
            f"- **Wants** (Food, Travel, Shopping, Entertainment): Current: **{wants_pct:.1f}%** of income (Target: 30%)\n"
            f"- **Savings**: Current: **{savings_pct:.1f}%** of income (Target: 20%)\n\n"
        )
        
        # Recommendations
        recommendations = []
        if savings_pct < 20:
            recommendations.append(
                f"- **Increase Savings**: Your savings rate (**{savings_pct:.1f}%**) is below the recommended 20%. "
                f"Try to find **₹{(income * 0.20) - savings:,.2f}** more per month to hit the 20% target."
            )
        else:
            recommendations.append(
                f"- **Excellent Saving**: Your savings rate (**{savings_pct:.1f}%**) is in excellent health! Hitting above 20% is great for long-term compound growth."
            )
            
        if wants_pct > 30:
            top_wants = sorted(
                [(cat, categories.get(cat, 0.0)) for cat in ['Food', 'Travel', 'Shopping', 'Entertainment']],
                key=lambda x: x[1], reverse=True
            )
            if top_wants:
                recommendations.append(
                    f"- **Curtail Wants**: Spending **{wants_pct:.1f}%** on wants is a bit high. Your top discretionary spending is on **{top_wants[0][0]}** (₹{top_wants[0][1]:,.2f}). "
                    f"Trimming this by 15% would save you **₹{top_wants[0][1] * 0.15:,.2f}** monthly."
                )
            else:
                recommendations.append(
                    f"- **Curtail Wants**: Spending **{wants_pct:.1f}%** on wants is a bit high. Consider tracking and cutting down non-essential spend."
                )
            
        if needs_pct > 50:
            recommendations.append(
                f"- **Lower Fixed Costs**: Your fixed needs account for **{needs_pct:.1f}%** of your budget. "
                "Consider refinancing debts, negotiating utility rates, or exploring housing optimizations."
            )
            
        advice += "#### Actionable Guidance:\n" + "\n".join(recommendations)
        return advice

    # 2. Improve savings query (e.g. "improve", "save", "cut", "reduce", "increase savings")
    if any(k in query_lower for k in ['save', 'improve', 'cut', 'reduce', 'trim', 'increase']):
        top_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
        
        advice = (
            f"### How to Improve Your Savings Rate (Currently **{savings_rate:.1f}%**)\n\n"
            "Based on your actual expense distribution, here is your path to higher savings:\n\n"
        )
        
        if not top_cats:
            advice += (
                "- **Log More Expenses**: You don't have enough recorded expenditures. Add your day-to-day purchases to get custom analysis.\n"
                "- **Set a Automated Auto-Save**: Save 10% of every paycheck at the beginning of the month before spending."
            )
            return advice
            
        main_cat, main_amt = top_cats[0]
        advice += (
            f"1. **Optimize your top category ({main_cat})**: You spend **₹{main_amt:,.2f}** here. "
            f"Reducing your {main_cat} spending by **20%** will save you **₹{main_amt * 0.20:,.2f}** a month!\n"
        )
        
        if len(top_cats) > 1:
            sub_cat, sub_amt = top_cats[1]
            advice += (
                f"2. **Trim your secondary category ({sub_cat})**: You spend **₹{sub_amt:,.2f}** here. "
                f"Reducing {sub_cat} by **15%** will save you **₹{sub_amt * 0.15:,.2f}** a month.\n"
            )
            
        advice += (
            "3. **Pay Yourself First**: Transfer 15-20% of your earnings to a savings account immediately upon receiving income.\n"
            "4. **Review Subscriptions**: Audit monthly bills. Cancel unused gym memberships, streaming services, or software subscriptions."
        )
        return advice
        
    # 3. Emergency fund or runway (e.g. "emergency", "runway", "safety", "invest")
    if any(k in query_lower for k in ['emergency', 'runway', 'safety', 'fund', 'invest']):
        avg_monthly_exp = sum(monthly_expenses.values()) / (len(monthly_expenses) if monthly_expenses else 1)
        if avg_monthly_exp == 0:
            avg_monthly_exp = expenses or 500.00
            
        dependents = profile.get('dependents', 0)
        is_family = profile.get('income_type') == 'family'
        
        low_target_months = (3 + dependents) if is_family else 3
        high_target_months = (6 + dependents) if is_family else 6
        
        low_target = avg_monthly_exp * low_target_months
        high_target = avg_monthly_exp * high_target_months
        
        runway_desc = f"{low_target_months}-Month Family Net" if is_family else "3-Month Safety Net"
        runway_high_desc = f"{high_target_months}-Month Family Net" if is_family else "6-Month Safety Net"
        
        return (
            f"### Emergency Fund & Runway Advisor\n\n"
            f"Your average monthly expenses are **₹{avg_monthly_exp:,.2f}**.\n"
            f"As a **{profile['income_type'].capitalize()}** budget with **{dependents}** dependents, we recommend a target buffer of:\n\n"
            f"- **{runway_desc} (Low Risk Profile)**: Target: **₹{low_target:,.2f}**\n"
            f"- **{runway_high_desc} (High Stability Target)**: Target: **₹{high_target:,.2f}**\n\n"
            f"Your current total savings balance is **₹{savings:,.2f}**.\n\n"
            f"**Recommendation**:\n" +
            (f"You have fully funded your {low_target_months}-month safety net! You can start looking at long-term investments (like index funds) with your surplus savings."
             if savings >= low_target else
             f"You need **₹{low_target - savings:,.2f}** more to reach your emergency reserve milestone. Prioritize building this liquid reserve before investing in volatile assets.")
        )
        
    # 4. Decision making / shopping decisions (e.g. "buy", "purchase", "spend", "cost")
    if any(k in query_lower for k in ['buy', 'purchase', 'spend', 'cost', 'should i']):
        import re
        amounts = re.findall(r'(?:\$|₹|[Rr][Ss]\.?)?\s*(\d+(?:,\d+)*(?:\.\d+)?)', query)
        price = None
        if amounts:
            try:
                price = float(amounts[0].replace(',', ''))
            except:
                pass
                
        if price is not None:
            if price > savings:
                return (
                    f"### Purchase Decision Advisor\n\n"
                    f"**Verdict: Caution ❌ Do not buy this now.**\n\n"
                    f"The item costs **₹{price:,.2f}**, which exceeds your total liquid savings (**₹{savings:,.2f}**). "
                    "Making this purchase would put you in a negative cash buffer. Consider saving up specifically for this item over the coming months."
                )
            elif price > (savings * 0.10):
                months_to_save = price / (savings_rate * income / 100) if (savings_rate > 0 and income > 0) else 3
                return (
                    f"### Purchase Decision Advisor\n\n"
                    f"**Verdict: Think it over ⚠️ Major Purchase.**\n\n"
                    f"At **₹{price:,.2f}**, this represents **{price / savings * 100:.1f}%** of your total savings. "
                    f"It would take about **{max(1, round(months_to_save)):d} month(s)** of saving to replace this amount. "
                    "Wait 48 hours to make sure it's a need and not an impulse buy."
                )
            else:
                return (
                    f"### Purchase Decision Advisor\n\n"
                    f"**Verdict: Safe to buy ✅ Minor Purchase.**\n\n"
                    f"The item costs **₹{price:,.2f}**, which is only **{price / savings * 100:.1f}%** of your liquid savings. "
                    "This purchase is safe and will not impact your short-term financial stability. Enjoy!"
                )
        else:
            return (
                "### Purchase Decision Helper\n\n"
                "If you are deciding on a purchase, please state the price of the item! For example: *'Should I buy a laptop for ₹80,000?'*\n\n"
                "I will evaluate it against your savings rate, income, and cash reserve to give you a recommended verdict."
            )

    # 5. Planner Specific: On Track / Target Savings status
    if any(k in query_lower for k in ['on track', 'meet my savings', 'track to meet', 'savings target', 'planner target']):
        target_val = plan_info['target_savings'] if plan_info else (income * 0.20)
        p_inc = plan_info['income'] if plan_info else income
        
        months_count = len(monthly_expenses) if monthly_expenses else 1
        hist_avg = savings / (months_count or 1)
        if hist_avg < 0:
            hist_avg = 0.0
            
        if hist_avg >= target_val:
            return (
                f"### Savings Target Analysis: **ON TRACK** 🟢\n\n"
                f"Your planned monthly savings goal is **₹{target_val:,.2f}** (Allowed spend: **₹{(p_inc - target_val):,.2f}**).\n\n"
                f"Historically, your net monthly savings average is **₹{hist_avg:,.2f}**. "
                f"Since your actual monthly savings exceed your target by **₹{hist_avg - target_val:,.2f}/month**, you are fully on track! "
                f"Keep maintaining your current budget rules to guarantee meeting your long-term milestones."
            )
        else:
            defect = target_val - hist_avg
            top_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
            suggested_cut = ""
            if top_cats:
                cat_name, cat_amt = top_cats[0]
                suggested_cut = f"Consider reducing your discretionary spend on **{cat_name}** (currently **₹{cat_amt:,.2f}**) by **{(defect / cat_amt * 100) if cat_amt > defect else 15:.1f}%** to easily recover the deficit."
            else:
                suggested_cut = "Consider trimming discretionary categories like Dining, Shopping, and Travel by 10-15%."
                
            return (
                f"### Savings Target Analysis: **ACTION REQUIRED** ⚠️\n\n"
                f"Your planned monthly savings goal is **₹{target_val:,.2f}**, but your historical monthly net savings average is **₹{hist_avg:,.2f}**.\n\n"
                f"You have a monthly savings deficit of **₹{defect:,.2f}**. "
                f"To hit your target, you must optimize your budget. {suggested_cut}\n\n"
                f"**Adviser Tip**: Transfer your target savings of **₹{target_val:,.2f}** into a separate savings account immediately when you receive income, rather than saving what is left at the end of the month."
            )

    # 6. Planner Specific: HYSA APY Projections
    if any(k in query_lower for k in ['apy', 'interest', 'future value', 'compounding', 'grow', '12 months']):
        target_val = plan_info['target_savings'] if plan_info else (income * 0.20)
        
        r = 0.05
        n = 12
        months = 12
        total_contributed = target_val * months
        future_value = target_val * (((1 + r/n)**months - 1) / (r/n))
        interest_earned = future_value - total_contributed
        
        return (
            f"### Savings Growth Projections (5.0% APY)\n\n"
            f"If you save your planned monthly target of **₹{target_val:,.2f}** inside a High-Yield Savings Account (HYSA):\n\n"
            f"- **Monthly Contribution**: **₹{target_val:,.2f}**\n"
            f"- **Total Contributed (12 Months)**: **₹{total_contributed:,.2f}**\n"
            f"- **Interest Earned (12 Months)**: **₹{interest_earned:,.2f}**\n"
            f"- **Total Account Value**: **₹{future_value:,.2f}**\n\n"
            f"**Actionable Advice**: Standard checking accounts pay less than 0.05% interest. Moving your emergency reserve to a 5.0% APY HYSA yields an extra **₹{interest_earned:,.2f}** in passive interest growth over a year!"
        )

    # 7. Planner Specific: Optimize Allowed Expenses
    if any(k in query_lower for k in ['allowed', 'optimize', 'trim', 'allowed expenses', 'budget options']):
        target_val = plan_info['target_savings'] if plan_info else (income * 0.20)
        allowed_exp = plan_info['allowed_expenses'] if plan_info else (income * 0.80)
        
        return (
            f"### Allowed Expenses Optimization Helper\n\n"
            f"Your allowed monthly spending limit is **₹{allowed_exp:,.2f}** in order to meet your savings target.\n\n"
            f"Here are 3 ways to stay under your **₹{allowed_exp:,.2f}** allowed expenses budget:\n\n"
            f"1. **Audit Fixed Needs**: Ensure housing, utility bills, and insurance do not exceed 50% of your budget. Negotiate subscriptions or internet packages.\n"
            f"2. **Implement Envelope Budgeting**: Split your remaining allowed spend into weekly food/shopping envelopes. Once a week's envelope is empty, wait until the next week to spend.\n"
            f"3. **Track Variable Wants**: Cut non-essential spending on streaming services, gyms, or dining out by 15% to buffer your savings runway."
        )

    # General fallback
    return (
        f"### Financial Advisor Tips for **{username}**\n\n"
        "Here are 3 core financial rules to guide your decision-making:\n\n"
        "1. **The 50/30/20 Rule**: Allocate 50% of monthly income to Needs, 30% to discretionary Wants, and 20% to Savings.\n"
        f"   - *Your current breakdown*: Wants/Needs: **{(expenses/income*100) if income > 0 else 0:.1f}%**, Savings: **{savings_rate:.1f}%**.\n"
        "2. **Rule of 72**: Divide 72 by your annual interest rate to find when your money doubles. Hitting a 5% savings interest rate will double your savings in 14.4 years.\n"
        "3. **The 10% Rule**: Before buying any non-essential item, make sure it costs less than 10% of your liquid savings. If not, wait 30 days."
    )

@dashboard_bp.route('/api/profile', methods=['POST'])
@login_required
def save_profile_api():
    """Saves user financial profile parameters (income source, type, dependents)."""
    user_id = g.user['id']
    data = request.get_json() or {}
    
    income_source = data.get('income_source', 'Salary').strip()
    income_type = data.get('income_type', 'individual').strip()
    dependents = data.get('dependents', 0)
    
    # Validation
    if not income_source:
        return jsonify({'error': 'Income source is required'}), 400
    if income_type not in ['individual', 'family']:
        return jsonify({'error': 'Invalid income type'}), 400
    try:
        dependents = int(dependents)
        if dependents < 0:
            dependents = 0
    except ValueError:
        dependents = 0
        
    ProfileModel.save_profile(user_id, income_source, income_type, dependents)
    return jsonify({
        'success': True,
        'message': 'Profile saved successfully!',
        'profile': {
            'income_source': income_source,
            'income_type': income_type,
            'dependents': dependents
        }
    })

