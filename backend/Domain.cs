namespace EnrichSystem.Api;

public enum CurrencyType { Copper, Amber }
public enum QuestKind { Daily, Bounty }
public enum ProgressPhase { P2, P3, P4 }

public class Quest
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public string Title { get; set; } = "";
    public string FlavorText { get; set; } = "";
    public CurrencyType Currency { get; set; }
    public decimal Reward { get; set; }
    public QuestKind Kind { get; set; }
    public bool Completed { get; set; }
    public int CompletionCount { get; set; }
}
public class ShopItem
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public string Name { get; set; } = "";
    public CurrencyType Currency { get; set; }
    public decimal Price { get; set; }
    public bool RequiresAwsAndN1 { get; set; }
    public bool RequiresWeightAndReading { get; set; }
}
public class ChronicleEntry
{
    public Guid Id { get; set; } = Guid.NewGuid();
    public DateTimeOffset At { get; set; } = DateTimeOffset.Now;
    public string Text { get; set; } = "";
    public CurrencyType Currency { get; set; }
    public decimal Delta { get; set; }
}
public record UnlockState(bool N1Passed, bool AwsSaaPassed, bool WeightLt62_5, bool ReadingDone)
{ public bool GuitarUnlocked => N1Passed && AwsSaaPassed; public bool PeripheralUnlocked => WeightLt62_5 && ReadingDone; }
public record DashboardDto(decimal Copper, decimal Amber, decimal GuitarFund, decimal ReturnHomeTarget, decimal ReturnHomeProgressPercent, ProgressPhase Phase, decimal Multiplier, UnlockState Unlocks);
public record RulebookDto(decimal CopperAnchorYen, decimal AmberBaseHours, decimal GuitarFundRate, decimal ReturnHomeTarget);
public record CreateQuestRequest(string Title, string FlavorText, CurrencyType Currency, decimal Reward, QuestKind Kind);
public record CreateShopItemRequest(string Name, CurrencyType Currency, decimal Price, bool RequiresAwsAndN1, bool RequiresWeightAndReading);
public record ChronicleEntryRequest(string Text, DateTimeOffset? At);
public record UpdatePhaseRequest(ProgressPhase Phase);
public record UpdateUnlockRequest(bool? N1Passed, bool? AwsSaaPassed, bool? WeightLt62_5, bool? ReadingDone);
public record ConvertCopperRequest(decimal CopperAmount);
public record AmnestyCheckRequest(DateTimeOffset WorkEndedAt, int StudyMinutes);
