// Floating radial menu (MENU_001): a disc split into four sectors, shown in the world in front of the user.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SailingRadialMenu.generated.h"

class UStaticMeshComponent;
class UTextRenderComponent;
class USceneComponent;

UENUM(BlueprintType)
enum class ESailingMenuPage : uint8
{
	Main,
	Settings,
	Wind,
	Scenarios,
	Volume
};

/** Sectors of the menu, clockwise from the top (see "Projekt interfejsu uzytkownika", Rys. 4.1b). */
UENUM(BlueprintType)
enum class ESailingMenuSector : uint8
{
	Resume = 0,
	VolumeUp = 1,
	EndSimulation = 2,
	VolumeDown = 3
};

UCLASS()
class SAILINGSIMULATOR_API ASailingRadialMenu : public AActor
{
	GENERATED_BODY()

public:
	ASailingRadialMenu();

	/** Outer radius of the disc, cm. */
	UPROPERTY(EditAnywhere, Category = "Menu", meta = (ClampMin = "5.0"))
	float RadiusCm = 26.0f;

	/** Radius of the dead zone in the middle, cm. */
	UPROPERTY(EditAnywhere, Category = "Menu", meta = (ClampMin = "0.0"))
	float InnerRadiusCm = 4.0f;

	/** Shows the menu at Location, turned towards ViewerLocation. */
	void ShowAt(const FVector& Location, const FVector& ViewerLocation);

	void HideMenu();

	bool IsMenuVisible() const { return bMenuVisible; }

	/**
	 * Tells the menu where the pointer is. Returns the sector under the pointer (as int, see ESailingMenuSector)
	 * or INDEX_NONE. OutPlaneHit is valid when bOutOnPlane is true.
	 */
	int32 UpdatePointer(const FVector& RayOrigin, const FVector& RayDirection, FVector& OutPlaneHit, bool& bOutOnPlane);

	void SetMenuPage(ESailingMenuPage NewPage);
	ESailingMenuPage GetMenuPage() const { return CurrentPage; }
	void SetStatusText(const FString& NewStatusText);
protected:
	virtual void BeginPlay() override;

private:
	void SetHighlightedSector(int32 Sector);

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<USceneComponent> MenuRoot;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<UStaticMeshComponent> Disc;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<UStaticMeshComponent> DividerA;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TObjectPtr<UStaticMeshComponent> DividerB;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TArray<TObjectPtr<UStaticMeshComponent>> SectorHighlights;

	UPROPERTY(VisibleAnywhere, Category = "Menu")
	TArray<TObjectPtr<UTextRenderComponent>> SectorLabels;

	bool bMenuVisible = false;
	int32 HighlightedSector = INDEX_NONE;

	ESailingMenuPage CurrentPage = ESailingMenuPage::Main;
};
