from django.shortcuts import render, redirect
from django.contrib import messages
from .models import HeadItem, HeadWaiter, KOT, SaleMaster, SaleDetails
from .forms import ItemForm, WaiterForm, KOTForm, SaleMasterForm, SaleDetailsForm
from django.contrib.auth import authenticate, login, logout

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.utils.timezone import now
from django.db.models import Sum
import json

from collections import defaultdict

from django.shortcuts import render
from .models import SaleMaster, HeadWaiter
from django.db.models import Q
from datetime import datetime
from django.utils.dateparse import parse_date
from django.db import transaction
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from django.utils import timezone
from io import BytesIO
from django.http import HttpResponse
from django.utils import timezone
from fpdf import FPDF
from django.db import transaction
from .forms import AdminLoginForm, DeleteOldRecordsForm, AdminChangePasswordForm
from .models import AdminAccess
from django.contrib.auth.models import User
try:
    from .models import AdminPassword
except Exception:
    # AdminPassword model not present — fallback to None.
    AdminPassword = None
# Replace 'Sale' with your actual model name if it's different

@login_required(login_url='login')
def home(request):
    # Aapka existing home logic
    return render(request, 'restapp/home.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')  # Login ke baad home page
        else:
            messages.error(request, "Invalid username or password")
    return render(request, 'restapp/login.html')
    

def logout_view(request):
    logout(request)
    return redirect('login')



# ---------- Item View ----------
def item_view(request):
    """
    Create new item or update existing item's rate.
    Logic:
     - If action == save:
         * extract item name from POST (defensive)
         * if item exists -> update rate directly (no form.is_valid check)
         * else -> validate form and create new item
     - If action == delete:
         * validate form (or use cleaned item name) and delete if exists
    """
    form = ItemForm()
    items = HeadItem.objects.all().order_by("item")

    if request.method == "POST":
        form = ItemForm(request.POST)
        action = (request.POST.get("action") or "").lower()

        # defensive: get item name from multiple possible places
        # prefer form data if available, fall back to raw POST
        raw_item = None
        if form.data.get("item"):
            raw_item = form.data.get("item")
        elif request.POST.get("item"):
            raw_item = request.POST.get("item")
        elif request.POST.get("id_item"):
            raw_item = request.POST.get("id_item")

        if raw_item is None:
            messages.error(request, "Item name is required.")
            return render(request, "restapp/item.html", {"form": form, "items": items})

        item_name = str(raw_item).strip()

        # ===== SAVE =====
        if action == "save":
            # Try update existing item first (no form.is_valid() needed for update)
            try:
                with transaction.atomic():
                    obj = HeadItem.objects.get(item=item_name)
                    # parse rate from form data (defensive)
                    rate_raw = form.data.get("rate") or request.POST.get("rate")
                    try:
                        rate = Decimal(str(rate_raw))
                    except (InvalidOperation, TypeError, ValueError):
                        messages.error(request, "Invalid rate value.")
                        return render(request, "restapp/item.html", {"form": form, "items": items})

                    old_rate = obj.rate
                    obj.rate = rate
                    obj.save()
                    messages.success(request, f"Updated rate for '{item_name}' ({old_rate} → {obj.rate})")
                    return redirect("item")

            except HeadItem.DoesNotExist:
                # Item doesn't exist — create new using form validation
                if not form.is_valid():
                    # show form with errors and posted values
                    messages.error(request, "Please correct the form errors.")
                    return render(request, "restapp/item.html", {"form": form, "items": items})

                try:
                    with transaction.atomic():
                        form.save()
                        messages.success(request, f"New item '{form.cleaned_data.get('item')}' added.")
                        return redirect("item")
                except Exception as e:
                    messages.error(request, f"Failed to create item: {e}")
                    return render(request, "restapp/item.html", {"form": form, "items": items})

        # ===== DELETE =====
        elif action == "delete":
            # For delete, prefer cleaned_data if possible
            if form.is_valid():
                item_name = form.cleaned_data.get("item")
            try:
                obj = HeadItem.objects.get(item=str(item_name).strip())
                obj.delete()
                messages.success(request, f"Item '{item_name}' deleted.")
            except HeadItem.DoesNotExist:
                messages.error(request, f"Item '{item_name}' not found.")
            return redirect("item")

        else:
            messages.error(request, "Unknown action.")
            return redirect("item")

    # GET
    return render(request, "restapp/item.html", {
        "form": form,
        "items": items,
    })
    
# ---------- Waiter View ----------
def waiter_view(request):
    form = WaiterForm()
    waiters = HeadWaiter.objects.all().order_by("waiter")

    if request.method == 'POST':
        form = WaiterForm(request.POST)

        if request.POST.get('action') == 'save':
            if form.is_valid():
                form.save()
                messages.success(request, "Waiter saved successfully!")
                return redirect('waiter')

        elif request.POST.get('action') == 'delete':
            name = request.POST.get('waiter')
            try:
                obj = HeadWaiter.objects.get(waiter=name)
                obj.delete()
                messages.success(request, "Waiter deleted successfully!")
                return redirect('waiter')
            except HeadWaiter.DoesNotExist:
                messages.error(request, "Waiter not found!")

    return render(request, 'restapp/waiter.html', {
        'form': form,
        'waiters': waiters
    })

def kot_create(request):
    table_filter = request.POST.get('table_no') or request.GET.get('table_no', '')
    
    if request.method == 'POST':
        form = KOTForm(request.POST)
        if form.is_valid():
            kot = form.save(commit=False)
            kot.billmade = False
            kot.save()
            messages.success(request, f"KOT Entry #{kot.entry_no} saved successfully!")
            # Clear Item & Qty but keep TableNo
            form = KOTForm(initial={'table_no': kot.table_no})
    else:
        form = KOTForm(initial={'table_no': table_filter})
    
    # Filter grid by TableNo
    kot_entries = KOT.objects.filter(billmade=False)
    if table_filter:
        kot_entries = kot_entries.filter(table_no=table_filter)
    
    context = {
        'form': form,
        'kot_entries': kot_entries,
    }
    return render(request, 'restapp/kot_create.html', context)

def kot_list(request):
    # Only show KOTs where billmade=False
    kots = KOT.objects.filter(billmade=False)
    return render(request, 'restapp/kot_list.html', {'kots': kots})

# ✅ KOT Update
def kot_update(request, pk):
    kot = get_object_or_404(KOT, pk=pk)
    if request.method == "POST":
        form = KOTForm(request.POST, instance=kot)
        if form.is_valid():
            form.save()
            messages.success(request, "KOT updated successfully!")
            return redirect("kot_list")
    else:
        form = KOTForm(instance=kot)
    return render(request, "restapp/kot_create.html", {"form": form, "kot": kot})

# ✅ KOT Delete
def kot_delete(request, pk):
    kot = get_object_or_404(KOT, pk=pk)
    if request.method == "POST":  # sirf POST request pe delete karega
        kot.delete()
        messages.success(request, "KOT deleted successfully!")
        return redirect("kot_list")
    # Agar GET se call hua to direct list pe bhej do (template ki zarurat nahi)
    return redirect("kot_list")

def get_next_billno():
    last = SaleMaster.objects.order_by('-billno').first()
    return (last.billno + 1) if last else 1




def sale_form(request, billno=None):
    waiters = HeadWaiter.objects.all()
    items = HeadItem.objects.all()

    if billno:  # Update Sale
        sale = get_object_or_404(SaleMaster, billno=billno)
        form = SaleMasterForm(request.POST or None, instance=sale)

        # Existing sale items
        details = SaleDetails.objects.filter(billno=sale)
        sale_items_json = json.dumps([
            {
                "name": d.item,
                "qty": d.qty,
                "rate": float(d.rate),
                "amt": float(d.itemamt)
            }
            for d in details
        ])
    else:       # New Sale
        sale = None
        form = SaleMasterForm(request.POST or None, initial={'billdate': date.today()})
        sale_items_json = "[]"

    # ---------------------------
    # 🔥 IF POST → SAVE SALE
    # ---------------------------
    if request.method == "POST":
        if form.is_valid():
            sale_obj = form.save(commit=False)

            # If billtime not given in form, set to current time:
            if not sale_obj.billtime:
                sale_obj.billtime = timezone.localtime().time()

            sale_obj.save()

            # 🔥 Delete old details (for update case) and re-insert
            if billno:
                SaleDetails.objects.filter(billno=sale_obj).delete()

            # Insert new items coming from JS
            items_json = request.POST.get("items_json", "[]")
            try:
                items_list = json.loads(items_json)
            except:
                items_list = []

            for it in items_list:
                SaleDetails.objects.create(
                    billno=sale_obj,
                    item=it["name"],
                    qty=int(it["qty"]),
                    rate=float(it["rate"]),
                    itemamt=float(it["amt"])
                )

            messages.success(request, "Sale saved successfully!")
            return redirect("sale_form", billno=sale_obj.billno)

    # ---------------------------

    context = {
        "sale": sale,
        "form": form,
        "sale_items_json": sale_items_json,
        "next_billno": get_next_billno(),
        "waiters": waiters,
        "items": items,
    }
    return render(request, "restapp/sale_form.html", context)

def get_table_items(request):
    table_no = request.GET.get("table_no")
    if not table_no:
        return JsonResponse({"error": "Table number is required"}, status=400)

    # Get pending KOT for that table
    kot_items = KOT.objects.filter(table_no=table_no, billmade=False)

    # Aggregate qty by item
    aggregated = kot_items.values("item__item").annotate(total_qty=Sum("qty"))
    result = []
    for ag in aggregated:
        item_obj = HeadItem.objects.get(item=ag["item__item"])
        result.append({
            "name": item_obj.item,
            "qty": ag["total_qty"],
            "rate": float(item_obj.rate),
            "amt": float(item_obj.rate) * ag["total_qty"],
        })

    return JsonResponse({"items": result})


def save_sale(request):
    if request.method == "POST":
        billno = int(request.POST.get("billno"))

        # ---- Get all values from form once ----
        tableno_raw = request.POST.get("tableno")
        party_val = request.POST.get("party")
        waiter_val = request.POST.get("waiter")
        billdate_val = request.POST.get("billdate")

        form = SaleMasterForm(request.POST)

        # Validate Table No
        if not tableno_raw:
            messages.error(request, "Table Number is required.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        tableno = int(tableno_raw)

        # Validate Party
        if not party_val or party_val.strip() == "":
            messages.error(request, "Party name is required.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # Validate Waiter
        if not waiter_val:
            messages.error(request, "Waiter is required.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # Get waiter instance
        try:
            waiter_obj = HeadWaiter.objects.get(pk=waiter_val)
        except HeadWaiter.DoesNotExist:
            messages.error(request, "Invalid Waiter selected.")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # ---------------------------
        # Start Atomic Transaction
        # ---------------------------
        from django.db import transaction
        from django.utils import timezone
        try:
            with transaction.atomic():

                # Create / Update SaleMaster (include billtime)
                # If your form supplies a time field named 'billtime' you can use that:
                form_billtime = request.POST.get("billtime")  # expects HH:MM[:SS] if present
                if form_billtime:
                    # try to parse simple HH:MM[:SS]
                    try:
                        parts = [int(p) for p in form_billtime.split(":")]
                        if len(parts) == 2:
                            bt = timezone.datetime.time(timezone.datetime(1,1,1,parts[0],parts[1]))
                        else:
                            bt = timezone.datetime.time(timezone.datetime(1,1,1,parts[0],parts[1],parts[2]))
                        billtime_value = bt
                    except Exception:
                        # fallback to server time if parse fails
                        billtime_value = timezone.localtime().time()
                else:
                    # default: server local time
                    billtime_value = timezone.localtime().time()

                sale, created = SaleMaster.objects.update_or_create(
                    billno=billno,
                    defaults={
                        "billdate": billdate_val,
                        "billtime": billtime_value,
                        "party": party_val.strip(),
                        "tableno": tableno,
                        "waiter": waiter_obj,
                        "billamt": request.POST.get("billamt") or 0,
                        "discountper": request.POST.get("discountper") or 0,
                        "discountamt": request.POST.get("discountamt") or 0,
                        "adjustment": request.POST.get("adjustment") or 0,
                        "netamt": request.POST.get("netamt") or 0,
                        "remark": request.POST.get("remark"),
                    },
                )

                # Recreate SaleDetails
                SaleDetails.objects.filter(billno=sale).delete()
                items_json = request.POST.get("items_json", "[]")
                items = json.loads(items_json)

                for it in items:
                    SaleDetails.objects.create(
                        billno=sale,
                        item=it["name"],
                        qty=it["qty"],
                        rate=it["rate"],
                        itemamt=it["amt"],
                    )

                # ---------------------------
                # Mark relevant KOT rows as billed
                # ---------------------------
                KOT.objects.filter(
                    table_no=str(tableno),
                    billmade=False
                ).update(billmade=True)

        except Exception as e:
            messages.error(request, f"Failed to save sale bill: {e}")
            return render(request, "restapp/sale_form.html", {
                "form": form,
                "sale": None,
                "sale_items_json": request.POST.get("items_json", "[]"),
                "next_billno": billno,
                "waiters": HeadWaiter.objects.all(),
                "items": HeadItem.objects.all(),
            })

        # Success message
        if created:
            messages.success(request, f"Sale Bill {billno} created successfully!")
        else:
            messages.success(request, f"Sale Bill {billno} updated successfully!")

        return redirect("sale_bill", billno=sale.billno)

    return redirect("sale_form")

def sale_report(request):
    # Get parameters
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    waiter_id = request.GET.get("waiter")
    report_type = request.GET.get("report_type", "date")

    # Default to today if not provided
    if not start_date:
        start_date = date.today().strftime("%Y-%m-%d")
    if not end_date:
        end_date = date.today().strftime("%Y-%m-%d")

    # Base queryset
    sales = SaleMaster.objects.all()
    if start_date:
        sales = sales.filter(billdate__gte=parse_date(start_date))
    if end_date:
        sales = sales.filter(billdate__lte=parse_date(end_date))

    if waiter_id and waiter_id != "all":
        sales = sales.filter(waiter_id=waiter_id)

    sales = sales.order_by("billdate")

    report_data = []

    if report_type == "date":
        # Group by Date
        grouped = (
            sales.values("billdate")
            .annotate(
                total_billamt=Sum("billamt"),
                total_discountamt=Sum("discountamt"),
                total_adjustment=Sum("adjustment"),
                total_netamt=Sum("netamt"),
            )
            .order_by("billdate")
        )
        for g in grouped:
            group_sales = sales.filter(billdate=g["billdate"])
            report_data.append({
                "group": g["billdate"],
                "items": group_sales,
                "totals": {
                    "total_billamt": g["total_billamt"],
                    "total_discountamt": g["total_discountamt"],
                    "total_adjustment": g["total_adjustment"],
                    "total_netamt": g["total_netamt"],
                }
            })

    elif report_type == "waiter":
        # Group by Date + Waiter
        grouped = (
            sales.values("billdate", "waiter__waiter")
            .annotate(
                total_billamt=Sum("billamt"),
                total_discountamt=Sum("discountamt"),
                total_adjustment=Sum("adjustment"),
                total_netamt=Sum("netamt"),
            )
            .order_by("billdate", "waiter__waiter")
        )
        for g in grouped:
            group_sales = sales.filter(
                billdate=g["billdate"],
                waiter__waiter=g["waiter__waiter"]
            )
            report_data.append({
                "group": f"{g['billdate']} - {g['waiter__waiter'] or 'No Waiter'}",
                "items": group_sales,
                "totals": {
                    "total_billamt": g["total_billamt"],
                    "total_discountamt": g["total_discountamt"],
                    "total_adjustment": g["total_adjustment"],
                    "total_netamt": g["total_netamt"],
                }
            })

    # Overall totals
    overall_totals = sales.aggregate(
        total_billamt=Sum("billamt"),
        total_discountamt=Sum("discountamt"),
        total_adjustment=Sum("adjustment"),
        total_netamt=Sum("netamt")
    )

    waiters = HeadWaiter.objects.all()

    context = {
        "report_data": report_data,
        "overall_totals": overall_totals,
        "start_date": start_date,
        "end_date": end_date,
        "waiters": waiters,
        "selected_waiter": waiter_id if waiter_id != "all" else None,
        "report_type": report_type,
    }
    return render(request, "restapp/sale_report.html", context)

def sale_bill(request, billno):
    # Bill master fetch karo
    sale = get_object_or_404(SaleMaster, billno=billno)
    
    # Bill ke saare items fetch karo
    details = SaleDetails.objects.filter(billno=sale)

    context = {
        "sale": sale,
        "details": details,
    }
    return render(request, "restapp/sale_bill.html", context)

def sale_summary(request):
    """
    Sale Summary view (uses SaleMaster.billtime if present).
    Returns rows plus grand_total (sum of amt/netamt).
    """
    start = request.GET.get('start_date')
    end = request.GET.get('end_date')

    qs = SaleMaster.objects.all().order_by('-billdate', '-billno')

    # apply filters
    if start:
        try:
            sd = datetime.strptime(start, '%Y-%m-%d').date()
            qs = qs.filter(billdate__gte=sd)
        except Exception:
            pass
    if end:
        try:
            ed = datetime.strptime(end, '%Y-%m-%d').date()
            qs = qs.filter(billdate__lte=ed)
        except Exception:
            pass

    rows = []
    grand_total = 0
    for s in qs:
        details_qs = SaleDetails.objects.filter(billno=s).values('item', 'qty', 'rate', 'itemamt')
        details = list(details_qs)

        time_str = ''
        if getattr(s, 'billtime', None):
            try:
                time_str = s.billtime.strftime("%H:%M")
            except Exception:
                time_str = str(s.billtime)

        # prefer netamt if present else billamt
        amt_val = s.netamt if getattr(s, 'netamt', None) is not None else s.billamt
        # ensure numeric
        try:
            amt_num = float(amt_val or 0)
        except Exception:
            amt_num = 0.0

        rows.append({
            'billno': s.billno,
            'date': s.billdate.isoformat() if s.billdate else '',
            'time': time_str,
            'tableno': s.tableno,
            'waiter': s.waiter.waiter if s.waiter else '',
            'amt': f"{amt_num:.2f}",
            'master_json': json.dumps({
                'party': s.party or '',
                'discountper': str(s.discountper),
                'discountamt': str(s.discountamt),
                'adjustment': str(s.adjustment),
                'netamt': str(s.netamt),
                'remark': s.remark or '',
            }),
            'details_json': json.dumps(details, default=str)
        })

        grand_total += amt_num

    context = {
        'rows': rows,
        'start_date': start or '',
        'end_date': end or '',
        'grand_total': f"{grand_total:.2f}",
    }
    return render(request, 'restapp/sale_summary.html', context)

def sale_summary_pdf(request):
    """
    Generate Sale Summary PDF (simple table) and return as attachment.
    Accepts GET params: start_date, end_date (YYYY-MM-DD).
    """
    start = request.GET.get('start_date')
    end = request.GET.get('end_date')

    qs = SaleMaster.objects.all().order_by('-billdate', '-billno')
    if start:
        try:
            sd = datetime.strptime(start, "%Y-%m-%d").date()
            qs = qs.filter(billdate__gte=sd)
        except Exception:
            pass
    if end:
        try:
            ed = datetime.strptime(end, "%Y-%m-%d").date()
            qs = qs.filter(billdate__lte=ed)
        except Exception:
            pass

    # Prepare rows and grand total (strings/numbers)
    rows = []
    grand_total = 0.0
    for s in qs:
        time_str = ''
        if getattr(s, 'billtime', None):
            try:
                time_str = s.billtime.strftime("%H:%M")
            except Exception:
                time_str = str(s.billtime)

        amt_val = s.netamt if getattr(s, 'netamt', None) is not None else s.billamt
        try:
            amt_num = float(amt_val or 0)
        except Exception:
            amt_num = 0.0

        # strip non-ascii from waiter/party/item texts for safety
        waiter_name = (s.waiter.waiter if s.waiter else '') 
        waiter_ascii = str(waiter_name).encode('ascii', 'ignore').decode()

        rows.append({
            'billno': s.billno,
            'date': s.billdate.isoformat() if s.billdate else '',
            'time': time_str,
            'tableno': s.tableno,
            'waiter': waiter_ascii,
            'amt': f"{amt_num:.2f}"
        })
        grand_total += amt_num

    # --- Build PDF ---
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, "Sale Summary", ln=True, align="C")
    pdf.set_font("Helvetica", size=10)
    range_text = f"Date range: {start or 'ALL'} - {end or 'ALL'}"
    pdf.cell(0, 6, range_text.encode('ascii', 'ignore').decode(), ln=True, align='C')
    pdf.cell(0, 6, f"Generated: {timezone.localtime().strftime('%Y-%m-%d %H:%M')}", ln=True, align='C')
    pdf.ln(4)

    # Column widths
    col_w = [20, 25, 18, 18, 55, 22]  # BillNo, Date, Time, Table, Waiter, Amt
    header_h = 7
    row_h = 6

    # header
    pdf.set_font("Helvetica", "B", 10)
    headers = ["Bill No", "Date", "Time", "Table", "Waiter", "Amt"]
    for w, h in zip(col_w, headers):
        pdf.cell(w, header_h, h, border=1, align='C')
    pdf.ln(header_h)
    pdf.set_font("Helvetica", size=10)

    # rows
    if not rows:
        pdf.cell(0, 8, "No records found for selected dates.", ln=True)
    else:
        for r in rows:
            if pdf.get_y() > 270:
                pdf.add_page()
                # re-draw header
                pdf.set_font("Helvetica", "B", 10)
                for w, h in zip(col_w, headers):
                    pdf.cell(w, header_h, h, border=1, align='C')
                pdf.ln(header_h)
                pdf.set_font("Helvetica", size=10)

            pdf.cell(col_w[0], row_h, str(r['billno']), border=1)
            pdf.cell(col_w[1], row_h, r['date'], border=1)
            pdf.cell(col_w[2], row_h, r['time'], border=1)
            pdf.cell(col_w[3], row_h, str(r['tableno']), border=1)
            # waiter might be longer; use multi_cell for that column row
            x_before = pdf.get_x()
            y_before = pdf.get_y()
            pdf.multi_cell(col_w[4], row_h, r['waiter'], border=1)
            new_y = pdf.get_y()
            consumed = int((new_y - y_before) / row_h) or 1
            pdf.set_xy(x_before + col_w[4], y_before)
            pdf.cell(col_w[5], row_h * consumed, r['amt'], border=1, align='R')
            pdf.set_xy(10, new_y)

        # grand total row
        pdf.set_font("Helvetica", "B", 11)
        left_w = sum(col_w[:-1])
        pdf.cell(left_w, row_h, "Grand Total", border=1, align='R')
        pdf.cell(col_w[-1], row_h, f"{grand_total:.2f}", border=1, align='R')
        pdf.ln(row_h)

    # prepare response
    buffer = BytesIO()
    pdf.output(buffer)
    pdf_data = buffer.getvalue()
    buffer.close()

    response = HttpResponse(pdf_data, content_type='application/pdf')
    filename = f"sale_summary_{timezone.localtime().strftime('%Y%m%d_%H%M')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response



def sale_details_report(request):
    """
    Sale Details view (grouped by item):
    - GET: start_date, end_date (YYYY-MM-DD)
    - Renders grouped_items and grand_total for the template.
    """
    start = request.GET.get('start_date')
    end = request.GET.get('end_date')

    # fetch details; include SaleMaster via select_related for efficiency
    details_qs = SaleDetails.objects.select_related('billno').all().order_by('item', 'billno__billdate', 'billno__billno', 'entryno')

    # apply date filters (based on SaleMaster.billdate)
    if start:
        try:
            sd = datetime.strptime(start, '%Y-%m-%d').date()
            details_qs = details_qs.filter(billno__billdate__gte=sd)
        except Exception:
            pass
    if end:
        try:
            ed = datetime.strptime(end, '%Y-%m-%d').date()
            details_qs = details_qs.filter(billno__billdate__lte=ed)
        except Exception:
            pass

    # Build grouped structure: list of { item, lines, total_qty }
    grouped = []
    current_item = None
    current_lines = []
    grand_total = 0

    for d in details_qs:
        bm = d.billno  # SaleMaster instance

        # format date/time strings
        date_str = bm.billdate.isoformat() if getattr(bm, 'billdate', None) else ''
        time_str = ''
        if getattr(bm, 'billtime', None):
            try:
                time_str = bm.billtime.strftime("%H:%M")
            except Exception:
                time_str = str(bm.billtime)

        line = {
            'billno': bm.billno,
            'date': date_str,
            'time': time_str,
            'tableno': bm.tableno,
            'item': d.item,
            'qty': int(d.qty),
        }

        # grouping by item name (case-sensitive). Change to lower() if you want case-insensitive grouping.
        if current_item != d.item:
            # push previous group
            if current_item is not None:
                grouped.append({
                    'item': current_item,
                    'lines': current_lines,
                    'total_qty': sum(x['qty'] for x in current_lines)
                })
            # start a new group
            current_item = d.item
            current_lines = [line]
        else:
            current_lines.append(line)

        grand_total += int(d.qty)

    # push last group
    if current_item is not None:
        grouped.append({
            'item': current_item,
            'lines': current_lines,
            'total_qty': sum(x['qty'] for x in current_lines)
        })

    context = {
        'grouped_items': grouped,
        'grand_total': grand_total,
        'start_date': start or '',
        'end_date': end or '',
    }
    return render(request, 'restapp/sale_details.html', context)

# File: brokerapp/views.py
# --- add these imports at top of file (if not already present) ---


# --- append this view function ---
def sale_details_pdf(request):
    """
    FPDF version WITHOUT Unicode fonts.
    Automatically replaces all Unicode chars with safe ASCII.
    """
    start = request.GET.get('start_date')
    end = request.GET.get('end_date')

    # Fetch & filter
    details_qs = SaleDetails.objects.select_related('billno').all().order_by(
        'item', 'billno__billdate', 'billno__billno', 'entryno'
    )

    if start:
        try:
            sd = datetime.strptime(start, "%Y-%m-%d").date()
            details_qs = details_qs.filter(billno__billdate__gte=sd)
        except:
            pass

    if end:
        try:
            ed = datetime.strptime(end, "%Y-%m-%d").date()
            details_qs = details_qs.filter(billno__billdate__lte=ed)
        except:
            pass

    # ------------ GROUPING LOGIC ------------
    grouped = []
    current_item = None
    current_lines = []
    grand_total = 0

    for d in details_qs:
        bm = d.billno
        date_str = bm.billdate.isoformat() if bm.billdate else ""
        time_str = bm.billtime.strftime("%H:%M") if getattr(bm, "billtime", None) else ""

        # convert any unicode to safe ascii
        safe_item = str(d.item).encode("ascii", "ignore").decode()

        line = {
            "billno": bm.billno,
            "date": date_str,
            "time": time_str,
            "tableno": bm.tableno,
            "item": safe_item,
            "qty": d.qty,
        }

        if current_item != safe_item:
            if current_item is not None:
                grouped.append({
                    "item": current_item,
                    "lines": current_lines,
                    "total_qty": sum(x["qty"] for x in current_lines)
                })
            current_item = safe_item
            current_lines = [line]
        else:
            current_lines.append(line)

        grand_total += d.qty

    if current_item:
        grouped.append({
            "item": current_item,
            "lines": current_lines,
            "total_qty": sum(x["qty"] for x in current_lines)
        })

    # ------------ PDF GENERATION ------------
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)

    pdf.cell(0, 8, "Sale Details Report", ln=True, align="C")
    pdf.set_font("Helvetica", size=10)

    # clean date range text
    range_text = f"Date range: {start or 'ALL'} - {end or 'ALL'}"
    range_text = range_text.encode("ascii", "ignore").decode()

    pdf.cell(0, 6, range_text, ln=True, align="C")
    pdf.cell(0, 6, f"Generated: {timezone.localtime().strftime('%Y-%m-%d %H:%M')}", ln=True, align="C")
    pdf.ln(4)

    # Column widths
    col_w = [20, 25, 18, 18, 75, 18]
    header_h = 7
    row_h = 6

    def header_row():
        pdf.set_font("Helvetica", "B", 10)
        headers = ["Bill", "Date", "Time", "Table", "Item", "Qty"]
        for w, h in zip(col_w, headers):
            pdf.cell(w, header_h, h, border=1, align="C")
        pdf.ln(header_h)
        pdf.set_font("Helvetica", size=10)

    if not grouped:
        pdf.cell(0, 10, "No records found", ln=True)
    else:
        for g in grouped:
            pdf.set_font("Helvetica", "B", 11)
            pdf.cell(0, 6, f"Item: {g['item']}", ln=True)
            pdf.set_font("Helvetica", size=10)

            header_row()

            for line in g["lines"]:
                if pdf.get_y() > 270:
                    pdf.add_page()
                    header_row()

                pdf.cell(col_w[0], row_h, str(line["billno"]), border=1)
                pdf.cell(col_w[1], row_h, line["date"], border=1)
                pdf.cell(col_w[2], row_h, line["time"], border=1)
                pdf.cell(col_w[3], row_h, str(line["tableno"]), border=1)
                pdf.cell(col_w[4], row_h, line["item"], border=1)
                pdf.cell(col_w[5], row_h, str(line["qty"]), border=1, align="R")
                pdf.ln(row_h)

            # subtotal
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(sum(col_w[:-1]), row_h, f"Total {g['item']}", border=1, align="R")
            pdf.cell(col_w[-1], row_h, str(g["total_qty"]), border=1, align="R")
            pdf.ln(row_h + 2)
            pdf.set_font("Helvetica", size=10)

        # Grand total
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, f"Grand Total Qty: {grand_total}", ln=True, align="R")

    # output
    buffer = BytesIO()
    pdf.output(buffer)
    pdf_data = buffer.getvalue()

    resp = HttpResponse(pdf_data, content_type="application/pdf")
    resp["Content-Disposition"] = "attachment; filename=sale_details.pdf"
    return resp

def admin_login(request):
    """
    Admin login / change-password / exit view.
    - action=login: checks password and sets request.session['is_admin']=True
    - action=changepassword: only allowed when logged in
    - action=exit: clears admin session flag
    """
    form = AdminLoginForm(request.POST or None)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "login":
            if form.is_valid():
                pwd = form.cleaned_data["password"]
                admin_obj = AdminAccess.objects.first()
                if admin_obj and admin_obj.check_password(pwd):
                    request.session["is_admin"] = True
                    messages.success(request, "Login successful — you can now access Delete Old Records.")
                    return redirect("delete_old_records")
                else:
                    messages.error(request, "Invalid password.")

        elif action == "changepassword":
            # require already logged-in admin to change password
            if not request.session.get("is_admin"):
                messages.error(request, "You must be logged in to change password.")
                return redirect("admin_login")
            if form.is_valid():
                new_pwd = form.cleaned_data["password"]
                admin_obj = AdminAccess.objects.first() or AdminAccess()
                admin_obj.set_password(new_pwd)
                admin_obj.save()
                messages.success(request, "Password changed successfully.")
                return redirect("admin_login")

        elif action == "exit":
            request.session.pop("is_admin", None)
            messages.info(request, "Exited admin mode.")
            return redirect("admin_login")

    return render(request, "restapp/admin_login.html", {"form": form})

def admin_change_password_view(request):
    """
    Render change-password form and handle saving.
    Uses AdminPassword model if present; otherwise updates the first superuser.
    """
    form = AdminChangePasswordForm(request.POST or None)
    admin_pw_obj = AdminPassword.objects.first() if AdminPassword is not None else None

    if request.method == "POST" and form.is_valid():
        old = form.cleaned_data["old_password"]
        new = form.cleaned_data["new_password"]

        # Case A: custom AdminPassword storage
        if admin_pw_obj:
            if not admin_pw_obj.check_password(old):
                messages.error(request, "Old password is incorrect.")
            else:
                admin_pw_obj.set_password(new)
                admin_pw_obj.save()
                messages.success(request, "Admin password changed successfully.")
                return redirect("admin_login")
        else:
            # Case B: change first superuser
            superuser = User.objects.filter(is_superuser=True).first()
            if not superuser:
                messages.error(request, "No superuser found to change password.")
            else:
                user = authenticate(username=superuser.username, password=old)
                if user is None:
                    messages.error(request, "Old password is incorrect.")
                else:
                    superuser.set_password(new)
                    superuser.save()
                    messages.success(request, "Superuser password changed successfully.")
                    return redirect("admin_login")

    return render(request, "restapp/admin_change_password.html", {"form": form})


def delete_old_records(request):
    """
    Delete records whose id <= N (N provided by user).
    Requires admin login (session flag).
    Confirmation modal is handled client-side in template.
    """
    if not request.session.get("is_admin"):
        messages.error(request, "Access denied. Please login as admin first.")
        return redirect("admin_login")

    form = DeleteOldRecordsForm(request.POST or None)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "delete" and form.is_valid():
            upto = form.cleaned_data["upto_id"]
            with transaction.atomic():
                qs = SaleMaster.objects.filter(billno__lte=upto)
                count = qs.count()
                if count == 0:
                    messages.info(request, "No records matched the provided range.")
                else:
                    qs.delete()
                    messages.success(request, f"Deleted {count} records (id 1 to {upto}).")
            return redirect("delete_old_records")

        elif action == "exit":
            request.session.pop("is_admin", None)
            messages.info(request, "Exited admin mode.")
            return redirect("admin_login")

    return render(request, "restapp/delete_old_records.html", {"form": form})