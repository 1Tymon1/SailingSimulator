// Player controller of the sailing simulator: pointer, grabbing the rig, radial menu and operator keys.
// Works with an HTC Vive Pro (OpenXR) and, for testing, with mouse and keyboard only.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "SailingTypes.h"
#include "BoatPlayerController.generated.h"

class ASailingBoat_v2;
class ASailingRadialMenu;
class ASailingSimulationManager;
class AStaticMeshActor;
class UCameraComponent;
class UInputAction;
class UMaterialInstanceDynamic;
class UMotionControllerComponent;
class USceneComponent;
class UTexture2D;
class UUserWidget;
struct FInputActionValue;

/** Not used any more (the cursor is a single dot now). Kept so that existing Blueprint data stays valid. */
UENUM(BlueprintType)
enum class EHandCursorState : uint8
{
    Neutral,
    Hover,
    Grabbing
};

UCLASS()
class SAILINGSIMULATOR_API ABoatPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	ABoatPlayerController();
	virtual void Tick(float DeltaTime) override;

	/** Not used any more: the menu is the radial menu in the world, which is also visible in VR. Kept so that Blueprint data is not lost. */
	UPROPERTY(EditDefaultsOnly, Category = "UI")
	TSubclassOf<UUserWidget> PauseWidgetClass;

	/** How far the pointer reaches when grabbing the wheel and the sheets, cm. */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction", meta = (ClampMin = "50.0"))
	float MaxInteractDistanceCm = 600.0f;

	/** Distance of the radial menu from the eyes, cm. */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction", meta = (ClampMin = "30.0"))
	float MenuDistanceCm = 70.0f;

	/** Hand movement that takes a sheet from fully eased to fully hauled in (VR), cm. */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction", meta = (ClampMin = "10.0"))
	float SheetPullLengthCm = 60.0f;

	/** Steering wheel degrees per unit of sideways mouse movement (desktop test mode). */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Desktop")
	float MouseSteeringSensitivity = 1.5f;

	/** Sheet travel (0..1) per unit of vertical mouse movement (desktop test mode). */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Desktop")
	float MouseSheetSensitivity = 0.01f;

	/** Desktop test mode only: lets the camera lean a little with the boat. Never used in VR. */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Desktop")
	bool bEnableDesktopCameraMotion = true;

	/** "End simulation" in the radial menu closes the application (CMND_003). When false the scenario is only stopped. */
	UPROPERTY(EditDefaultsOnly, Category = "Interaction")
	bool bQuitApplicationOnEnd = true;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void SetupInputComponent() override;

private:
	// ---------------------------------------------------------------- references

	UPROPERTY(Transient)
	TObjectPtr<ASailingBoat_v2> BoatRef = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<ASailingSimulationManager> Manager = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<ASailingRadialMenu> RadialMenu = nullptr;

	// cursor
	UPROPERTY(Transient)
	TObjectPtr<AStaticMeshActor> CursorDot = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> CursorMaterial = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> LoadedDefaultTexture = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> LoadedHandTexture = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UTexture2D> LoadedHoldHandTexture = nullptr;
	// end cursor

	/** Component of the pawn the camera hangs on (named "CameraPivot" in BP_Character). */
	UPROPERTY(Transient)
	TObjectPtr<USceneComponent> CameraPivot = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UCameraComponent> ViewCamera = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UMotionControllerComponent> RightHand = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UMotionControllerComponent> LeftHand = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<APawn> PreparedPawn = nullptr;

	/** Input actions of the VR template that carry the trigger and the menu button of the controllers. */
	UPROPERTY(Transient)
	TObjectPtr<UInputAction> TriggerActionRight = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> TriggerActionLeft = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> MenuActionRight = nullptr;

	UPROPERTY(Transient)
	TObjectPtr<UInputAction> MenuActionLeft = nullptr;

	// Assets of the earlier 2D cursor. Not used any more, kept so that Blueprint data is not lost.
	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Cursor")
	TSubclassOf<UUserWidget> HandCursorWidgetClass;

	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Cursor")
	TObjectPtr<UTexture2D> CursorDotTexture = nullptr;

	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Cursor")
	TObjectPtr<UTexture2D> CursorOpenHandTexture = nullptr;

	UPROPERTY(EditDefaultsOnly, Category = "Interaction|Cursor")
	TObjectPtr<UTexture2D> CursorClosedHandTexture = nullptr;

	// ---------------------------------------------------------------- state

	bool bVRActive = false;
	bool bVRPrepared = false;

	bool bMouseTriggerDown = false;
	bool bXRKeyTriggerDown = false;
	bool bXRAxisTriggerDown = false;
	bool bTriggerHeld = false;

	EBoatControl HoveredControl = EBoatControl::None;
	EBoatControl GrabbedControl = EBoatControl::None;
	FVector HoverLocation = FVector::ZeroVector;
	float GrabDistanceCm = 100.0f;

	bool bWheelPointerAngleValid = false;
	float LastWheelPointerAngleDeg = 0.0f;
	bool bHandLocationValid = false;
	FVector LastHandLocationInBoat = FVector::ZeroVector;

	int32 HoveredSector = INDEX_NONE;
	bool bResumeOnMenuClose = false;

	EHandCursorState CurrentCursorState = EHandCursorState::Neutral;
	bool bCursorTextureInitialized = false;
	FVector2D MenuMouseOffset = FVector2D::ZeroVector;

	// Scene blur while the menu is open: values of the camera that were replaced.
	bool bBlurApplied = false;
	bool bSavedOverrideFocalDistance = false;
	bool bSavedOverrideFstop = false;
	bool bSavedOverrideSensorWidth = false;
	bool bSavedOverrideColorGain = false;
	float SavedFocalDistance = 0.0f;
	float SavedFstop = 4.0f;
	float SavedSensorWidth = 24.576f;
	FVector4 SavedColorGain = FVector4(1.0, 1.0, 1.0, 1.0);

	float CameraBoatRoll = 0.0f;
	float CameraBoatPitch = 0.0f;

	// ---------------------------------------------------------------- per frame

	void ResolveReferences();
	void PreparePawn(APawn* InPawn);
	void UpdateVRState();
	void PrepareVR();
	void UpdateXRTriggerAxis();
	bool GetPointerRay(FVector& OutOrigin, FVector& OutDirection) const;
	UMotionControllerComponent* GetActiveHand() const;
	void UpdateHover(const FVector& RayOrigin, const FVector& RayDirection);
	void UpdateGrab(const FVector& RayOrigin, const FVector& RayDirection);
	void UpdateCursor(bool bHasRay, const FVector& RayOrigin, const FVector& RayDirection);
	void UpdateDesktopCamera(float DeltaTime);
	void UpdateOperatorHud();

	// ---------------------------------------------------------------- interaction

	void HandleTriggerPressed();
	void HandleTriggerReleased();
	void BeginGrab(EBoatControl Control, const FVector& RayOrigin);
	void EndGrab();

	bool IsMenuOpen() const;
	void ToggleMenu();
	void OpenMenu();
	void CloseMenu(bool bResume);
	void ExecuteMenuSector(int32 Sector);
	void SetSceneBlur(bool bEnable);
	void RefreshMenuStatusText();

	// ---------------------------------------------------------------- input handlers

	void MoveForward(float Value);
	void MoveRight(float Value);
	void BoatForward(float Value);
	void BoatTurn(float Value);
	void LookYaw(float Value);
	void LookPitch(float Value);

	void OnMouseTriggerPressed();
	void OnMouseTriggerReleased();
	void OnXRTriggerPressed();
	void OnXRTriggerReleased();
	void OnMenuButton();
	void OnMenuAction(const FInputActionValue& Value);

	// Operator (keyboard at the operator's desk)
	void OnScenario1();
	void OnScenario2();
	void OnScenario3();
	void OnStartOrResume();
	void OnOperatorPause();
	void OnEmergencyStop();
	void OnWindUp();
	void OnWindDown();
	void OnVolumeUp();
	void OnVolumeDown();
	void OnToggleHud();
	void OnReconnectSphere();
	void OnToggleDebug();

	void SelectScenario(int32 Index);
};
