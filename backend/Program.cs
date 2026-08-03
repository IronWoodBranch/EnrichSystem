using System.Text.Json.Serialization;
using EnrichSystem.Api;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.ConfigureHttpJsonOptions(o => o.SerializerOptions.Converters.Add(new JsonStringEnumConverter()));
builder.Services.AddDbContext<AppDbContext>(o => o.UseSqlite("Data Source=enrichsystem.db"));
builder.Services.AddCors(o => o.AddDefaultPolicy(p => p.AllowAnyOrigin().AllowAnyHeader().AllowAnyMethod()));
var app = builder.Build();
app.UseCors();
using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<AppDbContext>(); db.Database.EnsureCreated();
    if (!db.States.Any()) db.States.Add(new AppState());
    if (!db.Quests.Any()) db.Quests.AddRange(
        new Quest { Title="吃青蛙", FlavorText="把今天最痛苦的工作先砍掉", Currency=CurrencyType.Copper, Reward=2, Kind=QuestKind.Daily },
        new Quest { Title="日语绝境坚持", FlavorText="22:30 后仍然坐下学习 5 分钟", Currency=CurrencyType.Amber, Reward=1, Kind=QuestKind.Daily },
        new Quest { Title="东京退房 Boss", FlavorText="处理搬家退房手续与押金交涉", Currency=CurrencyType.Amber, Reward=3, Kind=QuestKind.Bounty });
    if (!db.ShopItems.Any()) db.ShopItems.AddRange(
        new ShopItem { Name="蒸汽眼罩", Currency=CurrencyType.Copper, Price=2 },
        new ShopItem { Name="懒惰券", Currency=CurrencyType.Amber, Price=60 },
        new ShopItem { Name="电吉他（本体）", Currency=CurrencyType.Amber, Price=180, RequiresAwsAndN1=true },
        new ShopItem { Name="吉他周边", Currency=CurrencyType.Amber, Price=120, RequiresWeightAndReading=true },
        new ShopItem { Name="回国机票", Currency=CurrencyType.Amber, Price=450 });
    db.SaveChanges();
}

AppState S(AppDbContext db) => db.States.Single();
decimal Mult(AppState s) => s.Phase switch { ProgressPhase.P2 => 1m, ProgressPhase.P3 => 1.5m, _ => 2m };
UnlockState Unlock(AppState s) => new(s.N1Passed,s.AwsSaaPassed,s.WeightLt62_5,s.ReadingDone);
DashboardDto Dash(AppState s) => new(s.Copper,s.Amber,s.GuitarFund,450,Math.Clamp(s.Amber/450*100,0,100),s.Phase,Mult(s),Unlock(s));
void Log(AppDbContext db, CurrencyType c, decimal d, string reason) { db.Ledger.Add(new LedgerEntry { Currency=c, Delta=d, Reason=reason }); }

app.MapGet("/api/dashboard", (AppDbContext db) => Dash(S(db)));
app.MapGet("/api/rules", () => new RulebookDto(200,1,500,450));
app.MapGet("/api/chronicle", (AppDbContext db) => db.Chronicle.OrderByDescending(x=>x.At));
app.MapPost("/api/chronicle", (ChronicleEntryRequest r, AppDbContext db) => { if(string.IsNullOrWhiteSpace(r.Text)) return Results.BadRequest(new {message="内容不能为空"}); var e=new ChronicleEntry {Text=r.Text.Trim(),At=r.At??DateTimeOffset.Now}; db.Chronicle.Add(e); db.SaveChanges(); return Results.Created($"/api/chronicle/{e.Id}",e); });
app.MapGet("/api/ledger", (AppDbContext db) => db.Ledger.OrderByDescending(x=>x.At));
app.MapGet("/api/quests", (AppDbContext db) => db.Quests);
app.MapPost("/api/quests", (CreateQuestRequest r, AppDbContext db) => { if(string.IsNullOrWhiteSpace(r.Title)||r.Reward<=0)return Results.BadRequest(new{message="任务标题和奖励必须有效"}); var q=new Quest{Title=r.Title.Trim(),FlavorText=r.FlavorText,Currency=r.Currency,Reward=r.Reward,Kind=r.Kind};db.Quests.Add(q);db.SaveChanges();return Results.Created($"/api/quests/{q.Id}",q); });
app.MapPut("/api/quests/{id:guid}", (Guid id, CreateQuestRequest r, AppDbContext db) => { var q=db.Quests.Find(id);if(q is null)return Results.NotFound();if(string.IsNullOrWhiteSpace(r.Title)||r.Reward<=0)return Results.BadRequest();q.Title=r.Title;q.FlavorText=r.FlavorText;q.Currency=r.Currency;q.Reward=r.Reward;q.Kind=r.Kind;db.SaveChanges();return Results.Ok(q); });
app.MapDelete("/api/quests/{id:guid}", (Guid id, AppDbContext db) => { var q=db.Quests.Find(id);if(q is null)return Results.NotFound();db.Quests.Remove(q);db.SaveChanges();return Results.NoContent(); });
app.MapPost("/api/quests/{id:guid}/complete", (Guid id, AppDbContext db) => { var s=S(db);var q=db.Quests.Find(id);if(q is null)return Results.NotFound();var today=DateOnly.FromDateTime(DateTime.Now);if(q.Kind==QuestKind.Bounty&&q.Completed)return Results.Conflict(new{message="悬赏任务已经完成"});if(q.Kind==QuestKind.Daily&&db.DailyClaims.Any(x=>x.QuestId==id&&x.Day==today))return Results.Conflict(new{message="今日已经结算"});var reward=Math.Round(q.Reward*Mult(s),1);if(q.Currency==CurrencyType.Copper)s.Copper+=reward;else s.Amber+=reward;q.CompletionCount++;if(q.Kind==QuestKind.Bounty)q.Completed=true;if(q.Kind==QuestKind.Daily)db.DailyClaims.Add(new DailyClaim{QuestId=id,Day=today});Log(db,q.Currency,reward,$"完成任务：{q.Title}");db.SaveChanges();return Results.Ok(new{quest=q,reward,dashboard=Dash(s)}); });
app.MapGet("/api/shop", (AppDbContext db) => db.ShopItems);
app.MapPost("/api/shop", (CreateShopItemRequest r, AppDbContext db) => { if(string.IsNullOrWhiteSpace(r.Name)||r.Price<=0)return Results.BadRequest();var i=new ShopItem{Name=r.Name.Trim(),Currency=r.Currency,Price=r.Price,RequiresAwsAndN1=r.RequiresAwsAndN1,RequiresWeightAndReading=r.RequiresWeightAndReading};db.ShopItems.Add(i);db.SaveChanges();return Results.Created($"/api/shop/{i.Id}",i); });
app.MapPut("/api/shop/{id:guid}", (Guid id, CreateShopItemRequest r, AppDbContext db) => {var i=db.ShopItems.Find(id);if(i is null)return Results.NotFound();if(string.IsNullOrWhiteSpace(r.Name)||r.Price<=0)return Results.BadRequest();i.Name=r.Name;i.Currency=r.Currency;i.Price=r.Price;i.RequiresAwsAndN1=r.RequiresAwsAndN1;i.RequiresWeightAndReading=r.RequiresWeightAndReading;db.SaveChanges();return Results.Ok(i);});
app.MapDelete("/api/shop/{id:guid}", (Guid id, AppDbContext db) => {var i=db.ShopItems.Find(id);if(i is null)return Results.NotFound();db.ShopItems.Remove(i);db.SaveChanges();return Results.NoContent();});
app.MapPost("/api/shop/{id:guid}/buy", (Guid id, AppDbContext db) => {var s=S(db);var i=db.ShopItems.Find(id);if(i is null)return Results.NotFound();var u=Unlock(s);if(i.RequiresAwsAndN1&&!u.GuitarUnlocked||i.RequiresWeightAndReading&&!u.PeripheralUnlocked)return Results.Conflict(new{message="商品尚未解锁"});if(i.Currency==CurrencyType.Copper&&s.Copper<i.Price||i.Currency==CurrencyType.Amber&&s.Amber<i.Price)return Results.BadRequest(new{message="余额不足"});if(i.Currency==CurrencyType.Copper)s.Copper-=i.Price;else s.Amber-=i.Price;Log(db,i.Currency,-i.Price,$"购买：{i.Name}");db.SaveChanges();return Results.Ok(Dash(s));});
app.MapPost("/api/phase", (UpdatePhaseRequest r, AppDbContext db) => {var s=S(db);s.Phase=r.Phase;db.SaveChanges();return Results.Ok(Dash(s));});
app.MapPost("/api/unlocks", (UpdateUnlockRequest r, AppDbContext db) => {var s=S(db);if(r.N1Passed.HasValue)s.N1Passed=r.N1Passed.Value;if(r.AwsSaaPassed.HasValue)s.AwsSaaPassed=r.AwsSaaPassed.Value;if(r.WeightLt62_5.HasValue)s.WeightLt62_5=r.WeightLt62_5.Value;if(r.ReadingDone.HasValue)s.ReadingDone=r.ReadingDone.Value;db.SaveChanges();return Results.Ok(Unlock(s));});
app.MapPost("/api/fund/convert", (ConvertCopperRequest r, AppDbContext db) => {var s=S(db);if(r.CopperAmount<=0||s.Copper<r.CopperAmount)return Results.BadRequest(new{message="铜币不足或参数无效"});s.Copper-=r.CopperAmount;var add=Math.Round(r.CopperAmount/500,2);s.GuitarFund+=add;Log(db,CurrencyType.Copper,-r.CopperAmount,"存入吉他基金");db.SaveChanges();return Results.Ok(new{spentCopper=r.CopperAmount,addedFund=add,dashboard=Dash(s)});});
app.MapPost("/api/amnesty/check", (AmnestyCheckRequest r, AppDbContext db) => {var s=S(db);var day=DateOnly.FromDateTime(r.WorkEndedAt.LocalDateTime);if(r.WorkEndedAt.Hour<22||r.StudyMinutes<5)return Results.Ok(new{triggered=false,message="需要 22:00 后且学习至少 5 分钟"});if(db.Ledger.Any(x=>x.Reason=="特赦令"&&DateOnly.FromDateTime(x.At.LocalDateTime)==day))return Results.Conflict(new{message="当天已经领取特赦奖励"});s.Amber+=1;Log(db,CurrencyType.Amber,1,"特赦令");db.SaveChanges();return Results.Ok(new{triggered=true,amberReward=1,dashboard=Dash(s)});});
app.Run();
