using Microsoft.EntityFrameworkCore;

namespace EnrichSystem.Api;

public class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    public DbSet<AppState> States => Set<AppState>();
    public DbSet<Quest> Quests => Set<Quest>();
    public DbSet<ShopItem> ShopItems => Set<ShopItem>();
    public DbSet<ChronicleEntry> Chronicle => Set<ChronicleEntry>();
    public DbSet<LedgerEntry> Ledger => Set<LedgerEntry>();
    public DbSet<DailyClaim> DailyClaims => Set<DailyClaim>();
}

public class AppState
{
    public int Id { get; set; } = 1;
    public decimal Copper { get; set; } = 12;
    public decimal Amber { get; set; } = 8;
    public decimal GuitarFund { get; set; }
    public ProgressPhase Phase { get; set; } = ProgressPhase.P2;
    public bool N1Passed { get; set; }
    public bool AwsSaaPassed { get; set; }
    public bool WeightLt62_5 { get; set; }
    public bool ReadingDone { get; set; }
}

public class LedgerEntry
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public DateTimeOffset At { get; set; } = DateTimeOffset.Now;
    public CurrencyType Currency { get; set; }
    public decimal Delta { get; set; }
    public string Reason { get; set; } = "";
}

public class DailyClaim
{
    public int Id { get; set; }
    public DateOnly Day { get; set; }
    public Guid QuestId { get; set; }
    public DateTimeOffset ClaimedAt { get; set; } = DateTimeOffset.Now;
}
